"""Junta os PDFs finais dos oito artigos num unico PDF, na ordem dos trabalhos, sem alterar as paginas.

Cada artigo entra inteiro, com as paginas copiadas como estao; o arquivo final ganha apenas um marcador
(bookmark) no inicio de cada trabalho, para o leitor saltar entre eles. Ao fim, confere que o total de
paginas e a soma das paginas dos oito artigos e que o texto de cada pagina e igual ao da pagina de origem.
Uso: python compilar_artigos.py   (requer pypdf)
"""
from pathlib import Path
from pypdf import PdfReader, PdfWriter

RAIZ = Path(__file__).resolve().parent
ARTIGOS = [
    ('Trabalho 1', 'Trabalho 1/artigo/artigo-perdas-semicondutores-trafo-af.pdf'),
    ('Trabalho 2', 'Trabalho 2/artigo/artigo-conversores-isolados-equivalentes.pdf'),
    ('Trabalho 3', 'Trabalho 3/artigo/artigo-carregador-forward-duas-chaves.pdf'),
    ('Trabalho 4', 'Trabalho 4/artigo/Trabalho4_Forward_15A.pdf'),
    ('Trabalho 5', 'Trabalho 5/artigo/Trabalho5_Condicionador_Serie_2kVA.pdf'),
    ('Trabalho 6', 'Trabalho 6/artigo/Trabalho6_NoBreak_3kVA.pdf'),
    ('Trabalho 7', 'Trabalho 7/artigo/Trabalho7_Inversor_Grid_6kW.pdf'),
    ('Trabalho 8', 'Trabalho 8/artigo/Trabalho8_Boost_PFC_7kW.pdf'),
]
SAIDA = RAIZ / 'Eletronica_Industrial_Trabalhos_1_a_8.pdf'

escritor = PdfWriter()
inicio, contagem = 0, []
for titulo, rel in ARTIGOS:
    leitor = PdfReader(RAIZ / rel)
    n = len(leitor.pages)
    escritor.append(leitor, import_outline=False)
    escritor.add_outline_item(titulo, inicio)
    contagem.append((titulo, n, inicio + 1))
    inicio += n
escritor.add_metadata({'/Title': 'Eletronica Industrial - Trabalhos 1 a 8'})
with open(SAIDA, 'wb') as f:
    escritor.write(f)

final = PdfReader(SAIDA)
assert len(final.pages) == inicio, (len(final.pages), inicio)
k = 0
for (titulo, rel), (_, n, _) in zip(ARTIGOS, contagem):
    origem = PdfReader(RAIZ / rel)
    for i in range(n):
        assert origem.pages[i].extract_text() == final.pages[k].extract_text(), (titulo, i + 1)
        k += 1
for titulo, n, p0 in contagem:
    print(f'{titulo}: {n} paginas, a partir da pagina {p0}')
print(f'{SAIDA.name}: {inicio} paginas')
