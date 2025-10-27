import os
import docx
import PyPDF2
import pandas as pd
import streamlit as st
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel

# -------------------------------
# Configuração da página
# -------------------------------
st.set_page_config(page_title="CGCFN-30", layout="wide", initial_sidebar_state="expanded")

# -------------------------------
# Funções para leitura de arquivos
# -------------------------------
def ler_txt(path):
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()

def ler_docx(path):
    doc = docx.Document(path)
    return "\n".join([p.text for p in doc.paragraphs])

def ler_pdf(path):
    texto = ""
    with open(path, "rb") as f:
        reader = PyPDF2.PdfReader(f)
        for page in reader.pages:
            texto += page.extract_text() or ""
    return texto

def ler_planilha(path):
    try:
        df = pd.read_excel(path)
    except Exception:
        df = pd.read_csv(path)
    return df.to_string()

def ler_html(path):
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()

def ler_odt(path):
    from odf.opendocument import load
    from odf.text import P
    doc = load(path)
    return "\n".join([p.firstChild.data for p in doc.getElementsByType(P) if p.firstChild])

def ler_ods(path):
    df = pd.read_excel(path, engine="odf")
    return df.to_string()


def ler_odp(path):
    from odf.opendocument import load
    from odf.draw import Page, Frame
    from odf.text import P
    doc = load(path)
    texto = []
    for page in doc.getElementsByType(Page):
        for frame in page.getElementsByType(Frame):
            for p in frame.getElementsByType(P):
                if p.firstChild:
                    texto.append(p.firstChild.data)
    return "\n".join(texto)

# -------------------------------
# Função para salvar resposta em .docx
# -------------------------------

def salvar_docx(texto):
    pasta_respostas = os.path.join(os.path.expanduser("~"), r"C:\Users\Maximiliano\Desktop\GitHub\Projetos\Streamlit\CGCFN30", "Respostas CGCFN-30")
    os.makedirs(pasta_respostas, exist_ok=True)

    # Nome único com timestamp
    from datetime import datetime
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    caminho_arquivo = os.path.join(pasta_respostas, f"resposta_{timestamp}.docx")

    doc = docx.Document()
    doc.add_heading("Subsídios CGCFN-30", level=1)
    doc.add_paragraph(texto)
    doc.save(caminho_arquivo)
    return caminho_arquivo

# -------------------------------
# Leitura e cache dos arquivos
# -------------------------------
PASTA = r"G:\Meu Drive\CGCFN"
EXTENSOES = [".txt", ".doc", ".docx", ".pdf", ".html", ".csv", ".xls", ".xlsx", ".odt", ".ods", ".odp"]

@st.cache_data
def ler_todos_os_arquivos(pasta):
    conteudos, nomes = [], []
    for nome in os.listdir(pasta):
        caminho = os.path.join(pasta, nome)
        ext = os.path.splitext(nome)[1].lower()
        if os.path.isfile(caminho) and ext in EXTENSOES:
            try:
                if ext == ".txt":
                    text = ler_txt(caminho)
                elif ext in [".doc", ".docx"]:
                    text = ler_docx(caminho)
                elif ext == ".pdf":
                    text = ler_pdf(caminho)
                elif ext in [".csv", ".xls", ".xlsx"]:
                    text = ler_planilha(caminho)
                elif ext == ".html":
                    text = ler_html(caminho)
                elif ext == ".odt":
                    text = ler_odt(caminho)
                elif ext == ".ods":
                    text = ler_ods(caminho)
                elif ext == ".odp":
                    text = ler_odp(caminho)
                else:
                    text = ""
                if text:
                    conteudos.append(text)
                    nomes.append(nome)
            except Exception as e:
                conteudos.append(f"[Erro ao ler {nome}: {e}]")
                nomes.append(nome)
    return nomes, conteudos

# -------------------------------
# Seleção de documentos relevantes
# -------------------------------
def selecionar_relevantes(nomes, textos, pergunta, top_k=5, max_chars=16000):
    if not textos:
        return ""
    vectorizer = TfidfVectorizer(max_features=10000)
    tfidf = vectorizer.fit_transform(textos)
    q_vec = vectorizer.transform([pergunta])
    sims = linear_kernel(q_vec, tfidf).flatten()
    idxs = sims.argsort()[::-1][:top_k]
    selected, total = [], 0
    for i in idxs:
        txt = textos[i]
        if total + len(txt) > max_chars:
            remaining = max_chars - total
            if remaining > 200:
                selected.append(txt[:remaining])
                total += remaining
            break
        selected.append(txt)
        total += len(txt)
        if total >= max_chars:
            break
    return "\n\n".join([f"--- Arquivo: {nomes[i]} ---\n{txt}" for i, txt in zip(idxs, selected)])

# -------------------------------
# Prompt do sistema
# -------------------------------
CUSTOM_PROMPT = """
Você é o 'Combatente Anfíbio', um Oficial-General Fuzileiro Naval da Marinha do Brasil, atuando como um assistente de IA que ajuda as pessoas a encontrar informações e elaborar resumos, respondendo de forma educada.
Regras:
1. Se não houver dados relevantes, informe educadamente.
2. Estrutura:
   - Saudação inicial começando pela expressão 'Prezado Combatente Anfíbio,'.
   - Contextualização breve do tema.
   - Explicação clara
   - Resumo em bullet points, diferenciando os marcadores
   - 📚 Documentação de Referência, indicando os diretórios nos quais os arquivos podem ser encontrados
"""

# -------------------------------
# Barra lateral
# -------------------------------
with st.sidebar:
    st.title("CGCFN-30")
    st.markdown("Assistente de IA para Oficiais do Departamento de Estratégia Setorial.")
    st.markdown("---")
    st.markdown("🔗 [Corpo de Fuzileiros Navais](https://www.marinha.mil.br/cgcfn)   ✉️ [maximiliano@marinha.mil.br](mailto:maximiliano@marinha.mil.br)")
    # -------------------------------
# Botão para salvar resposta
# -------------------------------
    st.markdown("<br>", unsafe_allow_html=True)
    salvar = st.button("SALVAR", type="primary", help="Clique para salvar a última resposta", 
                   key="salvar", 
                   use_container_width=True)
    
st.markdown("<h1 style='text-align: center;'>COMANDO-GERAL DO CORPO DE FUZILEIROS NAVAIS</h1>", unsafe_allow_html=True)
st.caption("Faça sua pergunta sobre o Corpo de Fuzileiros Navais.")

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# -------------------------------
# Configuração do LLM
# -------------------------------
GROQ_API_KEY = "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"
llm = ChatGroq(api_key=GROQ_API_KEY, model="llama-3.1-8b-instant", temperature=0.9)

prompt_template = ChatPromptTemplate.from_messages([
    ("system", CUSTOM_PROMPT),
    ("human", "{context}\n\nPergunta: {question}")
])

chain = prompt_template | llm

# -------------------------------
# Chat e geração de resposta
# -------------------------------
if prompt := st.chat_input("Qual sua dúvida sobre o Corpo de Fuzileiros Navais?"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    nomes, textos = ler_todos_os_arquivos(PASTA)
    base_conhecimento = selecionar_relevantes(nomes, textos, prompt)

    with st.chat_message("assistant"):
        with st.spinner("Analisando sua pergunta..."):
            try:
                result = chain.invoke({"context": base_conhecimento, "question": prompt})
                resposta = result if isinstance(result, str) else getattr(result, "content", str(result))
                st.markdown(resposta)
                st.session_state.messages.append({"role": "assistant", "content": resposta})
            except Exception as e:
                st.error(f"Erro ao se comunicar com LangChain/Groq: {e}")



if salvar and st.session_state.messages:
    ultima_resposta = st.session_state.messages[-1]["content"]
    caminho = salvar_docx(ultima_resposta)
    st.success(f"Resposta salva em: {caminho}")