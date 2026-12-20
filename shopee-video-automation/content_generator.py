"""
Content Generator
Gera headline, descrição, hashtags e SEO com a OpenAI
"""

import logging
import random
import re
from typing import Dict, List, Optional, Union

from ai_client import ask_json

logger = logging.getLogger(__name__)

HEADLINE_ITEM = {
    'type': 'object',
    'properties': {'angulo': {'type': 'string'}, 'texto': {'type': 'string'}},
    'required': ['angulo', 'texto'],
    'additionalProperties': False,
}
CAPTION_ITEM = {
    'type': 'object',
    'properties': {'description': {'type': 'string'}, 'hashtags': {'type': 'array', 'items': {'type': 'string'}}},
    'required': ['description', 'hashtags'],
    'additionalProperties': False,
}
SCHEMA = {
    'type': 'object',
    'properties': {
        'o_que_aparece': {'type': 'string'},        # o que a IA viu na foto/vídeo (para escrever sobre o real)
        'beneficio_principal': {'type': 'string'},
        'objecao': {'type': 'string'},              # a dúvida que mais trava a compra deste produto
        'headlines': {'type': 'array', 'items': HEADLINE_ITEM},
        'melhor': {'type': 'integer'},              # índice da headline escolhida pela própria IA (crítica)
        'legendas': {'type': 'array', 'items': CAPTION_ITEM},
        'seo_keywords': {'type': 'array', 'items': {'type': 'string'}},
        'short_name': {'type': 'string'},
    },
    'required': ['o_que_aparece', 'beneficio_principal', 'objecao', 'headlines', 'melhor', 'legendas',
                 'seo_keywords', 'short_name'],
    'additionalProperties': False,
}

# Ângulos da capa (adaptados das bibliotecas de ângulos/objeções/provas de copy, 29/11, para produto físico e para
# o público dela: mulheres 35+). Fora: escassez, urgência, prazo, preço, exclusividade, depoimento inventado.
ANGULOS = [
    ('Resultado na tela', 'o que acontece no vídeo, dito de forma concreta', 'O ovo desliza sem uma gota de óleo'),
    ('Pergunta de autodiagnóstico', 'pergunta sobre um incômodo real que ela responde "sim" na hora',
     'Sua calça marca a barriga quando você senta?'),
    ('Especificidade', 'um número, medida ou detalhe concreto que impressiona', 'Cabem 24 pares em 40 cm de parede'),
    ('Objeção respondida', 'responde a dúvida que trava a compra (tamanho, se chega igual, se é frágil, se dá trabalho)',
     'Veste do 44 ao 54 sem apertar'),
    ('Antes e depois', 'a mudança visível, em poucas palavras', 'Da pia lotada pro armário em 2 minutos'),
    ('Chamada ao público', 'fala direto com quem ela é', 'Pra quem passou dos 40 e não abre mão de conforto'),
    ('Curiosidade concreta', 'aponta um detalhe específico que o vídeo mostra', 'Repara no bolso escondido na lateral'),
    ('Ocasião', 'a cena em que ela vai usar (Natal, receber a família, presente, trabalho)',
     'A mesa da ceia pronta em 5 minutos'),
    ('Admissão honesta', 'admite um limite e vira credibilidade', 'Não é luxo: é o vestido que você vai usar toda semana'),
]
EMOJIS_FINAIS = {
    'Resultado na tela': ['😍', '✨', '🙌'], 'Pergunta de autodiagnóstico': ['🤔', '👀', '🙋‍♀️'],
    'Especificidade': ['😳', '📏', '👌'], 'Objeção respondida': ['🙌', '😌', '💛'], 'Antes e depois': ['✨', '😍', '🙌'],
    'Chamada ao público': ['💛', '🫶', '😉'], 'Curiosidade concreta': ['👀', '🤫', '😉'], 'Ocasião': ['💛', '🥂', '✨'],
    'Admissão honesta': ['😉', '💛', '🙌'],
}
# Clichês que deixavam as headlines/legendas com cara de robô: proibidos no texto e conferidos depois
CLICHES = ['olha esse achado', 'não acreditei', 'nao acreditei', 'você precisa', 'voce precisa', 'achadinho',
           'que transforma', 'transforme', 'facilita sua', 'facilita o seu', 'facilita seu', 'praticidade',
           'perfeito para', 'perfeita para', 'antes de comprar outro', 'ninguém te conta', 'ninguem te conta',
           'segredo', 'viralizou', 'queridinho', 'queridinha', 'sonho de consumo', 'indispensável', 'must have',
           'vai mudar sua vida', 'incrível', 'incrivel', 'puro encanto', 'toque de', 'eleve', 'arrase',
           'sem complicação', 'dia a dia mais', 'mais lindo', 'muito mais', 'garanta já']

# Legenda do Shopee Vídeo: descrição + hashtags juntas em até 150 caracteres, com 3 hashtags
LEGENDA_MAX = 150
HASHTAGS = 3

EMOJI_RE = re.compile('[\U0001F000-\U0001FFFF\u2600-\u27BF\u2B00-\u2BFF\u200D\uFE0F]')


def cliches_in(text: str) -> List[str]:
    low = text.lower()
    return [c for c in CLICHES if c in low]


def plain_headline(headline: str) -> str:
    return ' '.join(EMOJI_RE.sub('', headline).split()).lower()


def fit_caption(description: str, hashtags: List[str]) -> str:
    """Corta a descrição (no fim de uma palavra) para que descrição + espaço + hashtags caibam em LEGENDA_MAX."""
    room = LEGENDA_MAX - len(' '.join(hashtags)) - 1
    description = ' '.join(description.split())
    if len(description) <= room:
        return description
    cut = description[:room - 1].rsplit(' ', 1)[0].rstrip(' ,;:-')
    return cut + '…'


def com_emoji(headline: str, angulo: str) -> str:
    """Tira os emojis que a IA tenha colocado e fecha com um emoji do ângulo."""
    texto = ' '.join(EMOJI_RE.sub('', headline).split())[:57].rstrip()
    return f"{texto} {random.choice(EMOJIS_FINAIS.get(angulo, ['👀']))}"


def rank_headlines(items: List[Dict], best: int, avoid: List[str]) -> List[Dict]:
    """A escolhida pela IA primeiro; fora as repetidas e as com clichê (vão para o fim, só se não houver outra)."""
    used = {plain_headline(a) for a in avoid}
    seen, good, bad = set(), [], []
    order = ([items[best]] if 0 <= best < len(items) else []) + items
    for h in order:
        key = plain_headline(h['texto'])
        if not key or key in seen or key in used:
            continue
        seen.add(key)
        (bad if cliches_in(h['texto']) or len(h['texto']) > 55 else good).append(h)
    return good + bad


PUBLICO = """PÚBLICO (Insights do Shopee Vídeo): quase 80% mulheres; 52% com 45+ anos, 23% com 35–44. Escreva para a
mulher adulta, no tom de uma amiga que testou e recomenda: direto, acolhedor, sem gíria jovem ("diva", "arrasa",
"tudo de bom"), sem exagero publicitário."""

HEADLINE_RULES = f"""HEADLINE DA CAPA (cover_title): é lida em 1 segundo, no meio do feed, em cima do vídeo.
- Ideal de 25 a 40 caracteres (máximo 50). Uma ideia só. SEM emoji (o emoji é colocado depois).
- CONCRETA: fala do que aparece no vídeo/foto e do benefício principal ou da objeção. Proibido o genérico que serve
  para qualquer produto ("olha esse achado", "você precisa disso", "facilita sua vida", "praticidade",
  "transforma sua casa", "não acreditei", "segredo", "queridinho", "incrível", "perfeito para").
- Teste: se trocar o produto e a frase continuar valendo, ela está ruim. Reescreva.
- Nada de preço, desconto, frete, "últimas unidades", "só hoje", "o melhor", "o mais vendido".
- Escreva 5 headlines, cada uma com um ÂNGULO DIFERENTE desta lista (campo angulo = o nome exato):
""" + '\n'.join(f'  • {n}: {d}. Ex.: "{ex}"' for n, d, ex in ANGULOS) + """
- Em "melhor", o índice (0 a 4) da que uma mulher de 45 anos entenderia em 1 segundo e mais teria vontade de
  assistir: a mais concreta e fiel ao vídeo."""

# Legenda: SEO da busca do Shopee Vídeo + uma razão concreta para comprar (geração inicial e "Outra legenda")
CAPTION_RULES = """LEGENDA (description): até 110 caracteres (com as 3 hashtags, a legenda inteira tem no máximo 150).
  1. COMECE pelo nome do produto do jeito que as pessoas buscam na Shopee, curto e natural (ex.: "Vestido midi floral
     com bojo", "Guirlanda de Natal 40cm", "Porta-tempero 2,3L"). Inclua quantidade, kit, tamanho ou modelo quando
     houver (a Shopee penaliza vídeo que omite quantidade/variação).
  2. Depois, UMA razão concreta para comprar, tirada da foto, do vídeo ou das avaliações: o benefício principal ou a
     resposta à objeção (ex.: "o bojo segura sem alça aparecendo", "chega montada, é só pendurar").
  3. Chamada final opcional e curta ("toca na sacolinha"). No máximo 1 emoji.
  Sem clichê ("que transforma", "deixa tudo mais lindo", "facilita o dia a dia", "praticidade", "toque de charme").
  Ruim: "Guirlanda de Natal que transforma sua porta em puro encanto natalino ✨ garanta já!"
  Boa: "Guirlanda de Natal 40cm com pinhas e laço: chega montada, é só pendurar na porta 🎄"
- hashtags: exatamente 3, sem acento, minúsculas, termos que as pessoas BUSCAM: 1 com a palavra-chave principal
  (ex.: #guirlandadenatal), 1 da categoria ou cauda longa (ex.: #decoracaonatalina), 1 de uso/ocasião/público
  (ex.: #portadecorada). Nada genérico como #shopee #achadinhos #promo."""

FACT_RULES = """REGRAS
- Use só o que está nos dados, na foto, no vídeo e nas avaliações: não invente características, medidas,
  benefícios, avaliações ou vendas. A COR e o modelo que você citar são os que aparecem no VÍDEO.
- Não cite preço, desconto, cupom nem frete grátis, e não compare preço ("mais barato", "economiza").
- Não crie falsa escassez ("últimas unidades", "só hoje", "corre que acaba"). Não diga que é o melhor ou o mais
  vendido; nunca mencione comissão."""

CAPTION_SCHEMA = {
    'type': 'object',
    'properties': {'legendas': {'type': 'array', 'items': CAPTION_ITEM}},
    'required': ['legendas'],
    'additionalProperties': False,
}
HEADLINES_SCHEMA = {
    'type': 'object',
    'properties': {'headlines': {'type': 'array', 'items': HEADLINE_ITEM}, 'melhor': {'type': 'integer'}},
    'required': ['headlines', 'melhor'],
    'additionalProperties': False,
}


def _facts(info: Dict) -> str:
    sold = info.get('sold')
    return (f"PRODUTO\n- Nome no anúncio: {info.get('name', 'Produto')}\n"
            f"- Nota: {info.get('rating') or 'não informada'}\n- Vendas: {sold or 'não informado'}\n")


def _with_images(text: str, images: Optional[List[Dict]], reviews: Optional[List[str]]) -> Union[str, List[Dict]]:
    if reviews:
        text += ("\nAVALIAÇÕES REAIS DOS COMPRADORES (a melhor fonte para o benefício e a objeção; use as palavras "
                 "delas):\n" + '\n'.join(f'- {r[:200]}' for r in reviews[:15]) + '\n')
    if not images:
        return text
    text += (f"\n(Imagens anexas: a 1ª é a FOTO DO ANÚNCIO; as outras são QUADROS DO VÍDEO que vai ser postado. "
             "Escreva sobre o que aparece no vídeo.)")
    return [{'type': 'text', 'text': text}] + images


class ContentGenerator:
    def generate(self, product_info: Dict, avoid_headlines: List[str] = (), images: Optional[List[Dict]] = None,
                 reviews: Optional[List[str]] = None) -> Dict:
        """
        Headline da capa (5 opções em ângulos diferentes; a melhor vai na capa e as outras ficam para "Outra
        headline"), 2 legendas, 3 hashtags, 10 palavras de SEO e nome curto (para o sub_id). A IA vê a foto do
        anúncio, quadros do vídeo e as avaliações (antes via só o nome do produto: saía tudo genérico).
        """
        try:
            logger.info(f"Gerando conteúdo para: {product_info.get('name', 'Produto')}")
            data = ask_json(_with_images(self._build_prompt(product_info, avoid_headlines), images, reviews),
                            SCHEMA, name='conteudo')
            heads = rank_headlines(data['headlines'], data['melhor'], list(avoid_headlines))
            if not heads:
                raise ValueError('nenhuma headline nova')
            caps = [self._caption(c) for c in data['legendas'] if c.get('description')] or \
                [self._caption({'description': product_info.get('name', ''), 'hashtags': []})]
            caps.sort(key=lambda c: bool(cliches_in(c['description'])))
            result = {
                'cover_title': com_emoji(heads[0]['texto'], heads[0]['angulo']),
                'cover_angulo': heads[0]['angulo'],
                'headlines_opcoes': heads[1:],
                'description': caps[0]['description'],
                'hashtags': caps[0]['hashtags'],
                'legendas_opcoes': caps[1:],
                'beneficio_principal': data['beneficio_principal'],
                'objecao': data['objecao'],
                'seo_keywords': data['seo_keywords'][:10],
                'short_name': data['short_name'],
            }
            logger.info(f"✅ Conteúdo gerado: {result['cover_title']} ({result['cover_angulo']})")
            return result
        except Exception as e:
            logger.error(f"Erro ao gerar conteúdo: {e}")
            return self._default_content(product_info)

    @staticmethod
    def _caption(c: Dict) -> Dict:
        hashtags = [h if h.startswith('#') else f'#{h}' for h in c.get('hashtags', [])][:HASHTAGS] or \
            ['#achadosshopee', '#shopeevideo', '#achadosrelampagos']
        return {'description': fit_caption(c['description'], hashtags), 'hashtags': hashtags}

    def new_headline(self, product_info: Dict, avoid_headlines: List[str], images: Optional[List[Dict]] = None,
                     reviews: Optional[List[str]] = None) -> str:
        """Headline nova para a capa (quando as opções guardadas acabaram), diferente das já usadas."""
        lista = '\n'.join(f'- {h}' for h in avoid_headlines) or '- nenhuma'
        prompt = (f"Você escreve a headline da capa dos vídeos do perfil Achados Relâmpagos no Shopee Vídeo.\n\n"
                  f"{_facts(product_info)}\n{PUBLICO}\n\n{HEADLINE_RULES}\n\nHeadlines já usadas para este "
                  f"produto (não repita nem parafraseie; use outros ângulos):\n{lista}\n\n{FACT_RULES}")
        data = ask_json(_with_images(prompt, images, reviews), HEADLINES_SCHEMA, name='headlines')
        heads = rank_headlines(data['headlines'], data['melhor'], avoid_headlines)
        if not heads:
            raise ValueError('a IA só devolveu headlines repetidas')
        return com_emoji(heads[0]['texto'], heads[0]['angulo'])

    def new_caption(self, product_info: Dict, avoid: List[str], images: Optional[List[Dict]] = None,
                    reviews: Optional[List[str]] = None) -> Dict:
        """Outra legenda + 3 hashtags, diferente das já sugeridas."""
        usadas = '\n'.join(f'- {a}' for a in avoid) or '- nenhuma'
        prompt = (f"Você escreve a legenda dos vídeos do perfil Achados Relâmpagos no Shopee Vídeo.\n\n"
                  f"{_facts(product_info)}\n{PUBLICO}\n\n{CAPTION_RULES}\n\nEscreva 2 legendas diferentes.\n"
                  f"Legendas já sugeridas (não repita nem parafraseie; traga outra razão para comprar):\n{usadas}\n\n"
                  f"{FACT_RULES}")
        data = ask_json(_with_images(prompt, images, reviews), CAPTION_SCHEMA, name='legenda')
        caps = [self._caption(c) for c in data['legendas'] if c.get('description')]
        caps.sort(key=lambda c: bool(cliches_in(c['description'])))
        if not caps:
            raise ValueError('a IA não devolveu legenda')
        return caps[0]

    def _build_prompt(self, product_info: Dict, avoid_headlines: List[str] = ()) -> str:
        usadas = ''
        if avoid_headlines:
            lista = '\n'.join(f'- {h}' for h in avoid_headlines)
            usadas = f"\nHeadlines já usadas para este produto (não repita nem parafraseie; use outros ângulos):\n{lista}\n"
        return f"""Você cria a capa e a legenda dos vídeos do perfil Achados Relâmpagos no Shopee Vídeo.

{_facts(product_info)}
{PUBLICO}

PRIMEIRO, olhe a foto e os quadros do vídeo e preencha:
- o_que_aparece: o produto como aparece no VÍDEO (cor, modelo, quantidade, a cena de uso), em 1 frase.
- beneficio_principal: o resultado na vida de quem usa (não a ficha técnica nem "praticidade"), em 1 frase.
- objecao: a dúvida que mais trava a compra DESTE produto (ex.: "será que serve em mim?", "chega igual à foto?",
  "parece frágil", "dá trabalho de montar") e o que no vídeo/avaliações responde, em 1 frase.

{HEADLINE_RULES}
{usadas}
{CAPTION_RULES}
- legendas: escreva 2, com razões diferentes (uma pelo benefício principal, outra respondendo a objeção).
- seo_keywords: 10 palavras-chave que uma pessoa digitaria para buscar este produto, da mais para a menos relevante,
  sem repetir.
- short_name: nome curto do produto para identificação interna, 1 a 2 palavras, sem acento, sem espaço,
  cada palavra com inicial maiúscula (ex: "SapateiraBanco", "ConjuntoLinho").

{FACT_RULES}
"""

    # Sem IA (IA_TEXTOS=nao, 20/12) ou se a IA falhar: legenda com #publi no início e no fim, headline do título.
    DEFAULT_HASHTAGS = ['#ShopeeVideo', '#AchadosShopee', '#publi']   # o último fecha a legenda com #publi
    DEFAULT_ENDINGS = ['👀 Confira os detalhes no link do produto.',
                       '👀 Veja cores, medidas e avaliações no link do produto.',
                       '👀 Todos os detalhes estão no link do produto.']

    @staticmethod
    def _name(product_info: Dict) -> str:
        return ' '.join(str(product_info.get('name') or '').split()) or 'Produto'

    def default_caption(self, product_info: Dict, avoid: List[str] = ()) -> Dict:
        """Legenda padrão: "#publi <título do produto> 👀 …" + hashtags terminando em #publi (outra frase a cada pedido)."""
        hashtags = list(self.DEFAULT_HASHTAGS)
        options = [fit_caption(f"#publi {self._name(product_info)} {end}", hashtags) for end in self.DEFAULT_ENDINGS]
        fresh = [o for o in options if o not in set(avoid)]
        return {'description': (fresh or options)[0], 'hashtags': hashtags}

    def title_headline(self, product_info: Dict, avoid: List[str] = ()) -> str:
        """Headline da capa a partir do título do produto (5, 4, 6, 3 ou 7 primeiras palavras, até 40 caracteres)."""
        words = self._name(product_info).split()
        used = {plain_headline(a) for a in avoid}
        options = []
        for n in (5, 4, 6, 3, 7):
            text = ' '.join(words[:n])
            while len(text) > 40 and ' ' in text:
                text = text.rsplit(' ', 1)[0]
            if text and text not in options:
                options.append(text)
        fresh = [o for o in options if plain_headline(o) not in used]
        return com_emoji((fresh or options or ['Produto'])[0], 'Curiosidade concreta')

    def default_content(self, product_info: Dict, avoid_headlines: List[str] = ()) -> Dict:
        return self._default_content(product_info, avoid_headlines)

    def _default_content(self, product_info: Dict, avoid_headlines: List[str] = ()) -> Dict:
        """Conteúdo padrão sem IA (desligada ou falhou): todos os campos saem do título do produto da Shopee."""
        product_name = self._name(product_info)
        caption = self.default_caption(product_info)
        return {
            'cover_title': self.title_headline(product_info, list(avoid_headlines)),
            'description': caption['description'],
            'hashtags': caption['hashtags'],
            'beneficio_principal': '',
            'objecao': '',
            'seo_keywords': list(dict.fromkeys(
                [w for w in product_name.lower().split() if len(w) > 2]
                + ['shopee', 'achadinhos', 'achados', 'video', 'dicas', 'compras', 'novidade']
            ))[:10],
            'short_name': ''.join(w.capitalize() for w in product_name.split()[:2]) or 'Produto',
        }

    def validate_content(self, content: Dict) -> bool:
        """Valida se o conteúdo atende aos requisitos"""
        try:
            # Verificar descrição
            if not content.get('description') or len(content['description']) > LEGENDA_MAX:
                logger.warning("Descrição inválida")
                return False

            # Verificar hashtags
            hashtags = content.get('hashtags', [])
            if len(hashtags) != HASHTAGS or not all(h.startswith('#') for h in hashtags):
                logger.warning("Hashtags inválidas")
                return False

            # Verificar keywords (10 únicos)
            keywords = content.get('seo_keywords', [])
            if len(keywords) != 10 or len(set(keywords)) != 10:
                logger.warning("Keywords inválidas ou repetidas")
                return False

            # Verificar se há repetição entre campos
            all_words = set()
            desc_words = content['description'].lower().split()
            hashtag_words = [h.lower().replace('#', '') for h in hashtags]
            keyword_words = keywords

            all_words.update(desc_words + hashtag_words + keyword_words)

            if len(all_words) < len(desc_words) + len(hashtag_words) + len(keyword_words):
                logger.warning("Há palavras repetidas entre description, hashtags e keywords")
                return False

            logger.info("✅ Conteúdo validado com sucesso")
            return True

        except Exception as e:
            logger.error(f"Erro ao validar conteúdo: {e}")
            return False
