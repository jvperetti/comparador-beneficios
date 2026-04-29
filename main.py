import eel
import pandas as pd
import os
import re
import pdfplumber
import unicodedata
from difflib import SequenceMatcher
import tkinter as tk
from tkinter import filedialog

# ==============================================================================
# MOTOR DE AUDITORIA (Lógica pura, sem interface aqui)
# ==============================================================================
def normalizar_nome(nome):
    if pd.isna(nome) or not isinstance(nome, str): return ""
    nome = nome.upper()
    nome = "".join(c for c in unicodedata.normalize("NFD", nome) if unicodedata.category(c) != "Mn")
    nome = re.sub(r"[^A-Z\s]", " ", nome)
    return re.sub(r"\s+", " ", nome).strip()

def match_nomes_robusto(n1, n2):
    a, b = normalizar_nome(n1), normalizar_nome(n2)
    if not a or not b: return False
    if a == b: return True
    
    primeiro_nome_a = a.split()[0] if a.split() else ""
    primeiro_nome_b = b.split()[0] if b.split() else ""
    if primeiro_nome_a != primeiro_nome_b: return False
        
    tamanho_a, tamanho_b = len(a), len(b)
    if tamanho_a < tamanho_b:
        ratio_cortado = SequenceMatcher(None, a, b[:tamanho_a]).ratio()
    else:
        ratio_cortado = SequenceMatcher(None, a[:tamanho_b], b).ratio()
        
    ratio_geral = SequenceMatcher(None, a, b).ratio()
    return (ratio_cortado >= 0.85) or (ratio_geral >= 0.80)

def extrair_senior(caminho_pdf):
    registros = []
    with pdfplumber.open(caminho_pdf) as pdf:
        for page in pdf.pages:
            texto = page.extract_text()
            if not texto: continue
            
            for linha in texto.split('\n'):
                if any(x in linha for x in ["Total Empresa", "Cadastro", "Qtd.", "Unitário", "Apuração"]): continue
                
                if re.match(r'^\d+', linha.strip()):
                    nome_raw = re.sub(r'^\d+', '', linha)
                    nome_raw = re.sub(r'\d{2,}$', '', nome_raw)
                    
                    # 🧹 A SUPER GUILHOTINA (Normaliza antes, corta depois!)
                    nome_limpo = normalizar_nome(nome_raw.strip())
                    nome_limpo = re.sub(r'(TRI\s*LINHA|TROI|ONIBUS).*$', '', nome_limpo).strip()
                    
                    v_monetarios = re.findall(r'\d+[\.,]\d{2}', linha)
                    if len(v_monetarios) >= 1:
                        try:
                            valor = float(v_monetarios[-1].replace('.', '').replace(',', '.'))
                            if len(nome_limpo) > 5 and valor > 0:
                                registros.append({"Nome_Senior": nome_limpo, "Valor_Senior": valor})
                        except: pass
    df = pd.DataFrame(registros)
    return df.groupby('Nome_Senior')['Valor_Senior'].sum().reset_index()

def extrair_tri(caminho_pdf):
    registros = []
    with pdfplumber.open(caminho_pdf) as pdf:
        for page in pdf.pages:
            tables = page.extract_tables()
            for table in tables:
                for row in table:
                    if len(row) >= 6 and row[2] and row[4] and "R$" in str(row[4]):
                        str_nomes, str_valores = str(row[2]), str(row[4])
                        if '\n' in str_valores:
                            nomes, valores = str_nomes.split('\n'), str_valores.split('\n')
                            for i in range(min(len(nomes), len(valores))):
                                n_parte = normalizar_nome(nomes[i])
                                v_parte = valores[i].replace('R$', '').replace('.', '').replace(',', '.').strip()
                                try: registros.append({"Nome_TRI": n_parte, "Valor_TRI": float(v_parte)})
                                except: pass
                        else:
                            nome = normalizar_nome(str_nomes.replace('\n', ' '))
                            val = str_valores.replace('R$', '').replace('.', '').replace(',', '.').strip()
                            try: registros.append({"Nome_TRI": nome, "Valor_TRI": float(val)})
                            except: pass
    return pd.DataFrame(registros)

# ==============================================================================
# FUNÇÕES EXPOSTAS PARA O JAVASCRIPT (O BACK-END DO EEL)
# ==============================================================================

@eel.expose
def abrir_seletor_arquivo():
    """Abre a janela do Windows para selecionar o PDF e devolve o caminho para o JS"""
    root = tk.Tk()
    root.attributes("-topmost", True) # Mantém a janela na frente do navegador
    root.withdraw() # Esconde a janelinha principal do Tkinter
    caminho = filedialog.askopenfilename(filetypes=[("Arquivos PDF", "*.pdf")])
    return caminho

@eel.expose
def rodar_conciliacao(caminho_senior, caminho_tri):
    try:
        df_senior = extrair_senior(caminho_senior)
        df_tri = extrair_tri(caminho_tri)
        
        resultados = []
        df_tri_temp = df_tri.copy()
        
        for _, row_sen in df_senior.iterrows():
            nome_s = row_sen['Nome_Senior']
            val_s = row_sen['Valor_Senior']
            match = df_tri_temp[df_tri_temp['Nome_TRI'].apply(lambda x: match_nomes_robusto(nome_s, x))]
            
            if not match.empty:
                idx_tri = match.index[0]
                val_t = match.iloc[0]['Valor_TRI']
                nome_t = match.iloc[0]['Nome_TRI']
                dif = round(val_s - val_t, 2)
                
                status = "OK" if abs(dif) < 0.1 else "DIVERGENTE"
                resultados.append({
                    "nome_senior": nome_s, 
                    "nome_tri": nome_t, 
                    "val_senior": val_s, 
                    "val_tri": val_t, 
                    "dif": dif, 
                    "status": status
                })
                df_tri_temp.drop(idx_tri, inplace=True)
            else:
                resultados.append({
                    "nome_senior": nome_s, 
                    "nome_tri": "-", 
                    "val_senior": val_s, 
                    "val_tri": 0.0, 
                    "dif": val_s, 
                    "status": "FALTA_TRI"
                })

        for _, row_tri in df_tri_temp.iterrows():
            resultados.append({
                "nome_senior": "-", 
                "nome_tri": row_tri['Nome_TRI'], 
                "val_senior": 0.0, 
                "val_tri": row_tri['Valor_TRI'], 
                "dif": -row_tri['Valor_TRI'], 
                "status": "SOBRA_TRI"
            })

        # 🚀 A MÁGICA DA PRIORIDADE (MODELO EXCEL ANTIGO)
        # Definimos a ordem: Faltas e Sobras primeiro, depois Divergentes, por fim OK.
        ordem_status = {"FALTA_TRI": 0, "SOBRA_TRI": 1, "DIVERGENTE": 2, "OK": 3}
        resultados.sort(key=lambda x: ordem_status.get(x['status'], 99))

        return {"sucesso": True, "dados": resultados}
    
    except Exception as e:
        return {"sucesso": False, "erro": str(e)}

@eel.expose
def exportar_para_excel(dados):
    if not dados: return False
    
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    
    caminho_salvar = filedialog.asksaveasfilename(
        defaultextension=".xlsx",
        initialfile=f"Auditoria_VT_Nascimento_Priorizado.xlsx",
        filetypes=[("Excel", "*.xlsx")]
    )
    
    if caminho_salvar:
        df = pd.DataFrame(dados)
        
        # Como os dados já vêm ordenados do rodar_conciliacao, o Excel já sai perfeito!
        colunas = {
            "nome_senior": "Nome Sênior",
            "nome_tri": "Nome TRI",
            "val_senior": "Valor Sênior (R$)",
            "val_tri": "Valor TRI (R$)",
            "dif": "Diferença (R$)",
            "status": "Status"
        }
        df.rename(columns=colunas, inplace=True)
        df.to_excel(caminho_salvar, index=False)
        return True
    return False

if __name__ == '__main__':
    print("🚀 Iniciando o Motor de Auditoria do Grupo Nascimento...")
    
    # 1. Informa a pasta onde estão os arquivos web
    eel.init('web')
    
    print("✅ Servidor rodando nos bastidores!")
    print("👉 CLIQUE NO LINK ABAIXO OU COPIE PARA O SEU NAVEGADOR:")
    print("🌐 http://localhost:8000/index.html")
    print("-------------------------------------------------------")
    
    # 2. mode=None faz o servidor ligar sem tentar caçar o Chrome no seu PC
    try:
        eel.start('index.html', size=(1200, 800))
    except Exception as e:
        print(f"❌ Erro fatal: {e}")