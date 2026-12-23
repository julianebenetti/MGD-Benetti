"""
Agenda em lotes pelo horário da audiência (Relatório de Vendas do Shopee Vídeo, 01–30/11: a maior parte assiste das
21h à meia-noite; depois 15–18h, 12–15h e 18–21h; madrugada quase nada). 30 vídeos por dia desde 22/12 (antes 20), com lotes de hora em hora à
noite. Cada lote tem um horário quebrado (ex.: 20:13, nunca 20:00), o mesmo para os vídeos dele; o mesmo produto até
3 vezes no dia, nunca no mesmo lote nem em lotes vizinhos.
"""

import os
import random
from datetime import datetime, timedelta, time
from typing import Iterable, List, Optional
from zoneinfo import ZoneInfo

TZ = ZoneInfo(os.getenv('AGENDA_TIMEZONE', 'America/Sao_Paulo'))
# Lotes "hora:quantidade". Entram um pouco antes dos picos de audiência (o vídeo novo é distribuído na primeira hora):
# 11h (pico 12–15h), 14h (15–18h, o 2º maior), 17h (18–21h) e três lotes à noite (21h–meia-noite, o maior pico).
# AGENDA_HORARIOS no .env muda (ex.: "11:2,14:4,17:3,20:4,21:4,22:3"). Os antigos AGENDA_LOTES/AGENDA_POR_LOTE/
# AGENDA_POSTS_POR_DIA (lotes iguais) não valem mais: eram 30/dia, 9h–20h, sem lote depois das 21h.
# 22/12: 30 por dia em 10 lotes de 3, das 7h às 22h (antes: '11:2,14:4,17:3,20:4,21:4,22:3' = 20/dia em 6 lotes)
DEFAULT_SLOTS = '7:3,9:3,11:3,13:3,15:3,17:3,19:3,20:3,21:3,22:3'
OLD_DEFAULT_SLOTS = '11:2,14:4,17:3,20:4,21:4,22:3'


def _slots(raw: str) -> List[tuple]:
    out = []
    for part in raw.split(','):
        hour, _, size = part.strip().partition(':')
        if hour.strip().isdigit() and 0 <= int(hour) <= 23:
            out.append((int(hour), int(size) if size.strip().isdigit() and int(size) > 0 else 5))
    return sorted(out) or _slots(DEFAULT_SLOTS)


SLOTS = _slots(os.getenv('AGENDA_HORARIOS') or DEFAULT_SLOTS)
BATCH_HOURS = [h for h, _ in SLOTS]
BATCH_SIZES = dict(SLOTS)
BATCH_SIZE = max(BATCH_SIZES.values())   # maior lote (para textos)
POSTS_PER_DAY = sum(BATCH_SIZES.values())
START_HOUR = min(BATCH_HOURS)
END_HOUR = max(BATCH_HOURS) + 1
PERIODS = {'manhã': range(0, 12), 'tarde': range(12, 18), 'noite': range(18, 24)}
MIN_LEAD = timedelta(minutes=5)
# O mesmo produto pode entrar até tantas vezes no dia (pack com 5 vídeos, versões do que vende), nunca no mesmo lote
# nem em lotes vizinhos (ex.: 9h e 13h sim, 9h e 11h não). Antes de 17/11 era 1 por dia, o que esvaziava a agenda.
SAME_PRODUCT_PER_DAY = int(os.getenv('AGENDA_MESMO_PRODUTO_DIA', '3'))
MAX_DAYS_AHEAD = 60


def now() -> datetime:
    return datetime.now(TZ)


def period(t: datetime) -> str:
    return next((name for name, hours in PERIODS.items() if t.astimezone(TZ).hour in hours), '')


def batches(day) -> List[datetime]:
    """Os horários dos lotes do dia: minuto quebrado (3 a 27, nunca múltiplo de 5), sorteado pela data."""
    rng = random.Random(day.toordinal())
    out = []
    for hour in BATCH_HOURS:
        minute = rng.choice([m for m in range(3, 28) if m % 5])
        out.append(datetime.combine(day, time(hour, minute), TZ))
    return out


def next_slot(product_key: str, scheduled: Iterable[dict], current: Optional[datetime] = None,
              rng: Optional[random.Random] = None, last_posted: Optional[datetime] = None,
              posted: Iterable[dict] = ()) -> datetime:
    """
    O próximo lote com vaga: ainda não passou, tem menos vídeos que o tamanho do lote, o dia tem menos de POSTS_PER_DAY e
    o produto ainda não entrou SAME_PRODUCT_PER_DAY vezes no dia (nem neste lote ou nos vizinhos). `scheduled`: posts agendados ('scheduled_at', 'product_key'); `posted`: já postados
    ('posted_at', 'product_key'), que contam no limite do dia e na regra do mesmo produto.
    (`rng` e `last_posted` ficam por compatibilidade: os horários dos lotes já vêm da data.)
    """
    current = current or now()
    items = [(datetime.fromisoformat(p['scheduled_at']).astimezone(TZ), p['product_key'], True)
             for p in scheduled if p.get('scheduled_at')]
    items += [(datetime.fromisoformat(p['posted_at']).astimezone(TZ), p['product_key'], False)
              for p in posted if p.get('posted_at')]
    for offset in range(MAX_DAYS_AHEAD):
        day = (current + timedelta(days=offset)).date()
        day_items = [(w, k, s) for w, k, s in items if w.date() == day]
        same = [w for w, k, _ in day_items if k == product_key]
        if len(day_items) >= POSTS_PER_DAY or len(same) >= SAME_PRODUCT_PER_DAY:
            continue
        day_batches = batches(day)
        for n, slot in enumerate(day_batches):
            if slot < current + MIN_LEAD:
                continue
            in_batch = sum(1 for w, _, s in day_items if s and w.replace(second=0, microsecond=0) == slot)
            if in_batch >= BATCH_SIZES.get(slot.hour, BATCH_SIZE):
                continue
            # mesmo produto: nunca no mesmo lote; até 3 por dia, também não nos lotes vizinhos
            near = {b.replace(second=0, microsecond=0) for b in
                    (day_batches[max(n - 1, 0):n + 2] if SAME_PRODUCT_PER_DAY <= 3 else [slot])}
            if any(w.replace(second=0, microsecond=0) in near for w in same):
                continue
            return slot
    raise RuntimeError('Agenda cheia nos próximos 60 dias')


def same_product_ok(product_key: str, slot: datetime, others: Iterable[tuple]) -> bool:
    """
    O produto pode ir para esse lote pela regra do mesmo produto (até SAME_PRODUCT_PER_DAY no dia, nunca no mesmo lote
    nem nos vizinhos)? `others`: (horário, product_key) dos outros posts agendados/postados. Usado na troca de horário
    da prioridade (o tamanho do lote e o total do dia não mudam numa troca).
    """
    slot = slot.astimezone(TZ).replace(second=0, microsecond=0)
    same = [w.astimezone(TZ).replace(second=0, microsecond=0) for w, k in others
            if k == product_key and w.astimezone(TZ).date() == slot.date()]
    if len(same) >= SAME_PRODUCT_PER_DAY:
        return False
    day_batches = [b.replace(second=0, microsecond=0) for b in batches(slot.date())]
    if slot in day_batches and SAME_PRODUCT_PER_DAY <= 3:
        n = day_batches.index(slot)
        near = set(day_batches[max(n - 1, 0):n + 2])
    else:
        near = {slot}
    return not any(w in near for w in same)
