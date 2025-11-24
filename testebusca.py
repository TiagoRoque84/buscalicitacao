import requests
from datetime import datetime, timedelta, date
import unicodedata
import time

# --- 1. CONFIGURAÇÕES ---
dias_atras = 1  # Quantos dias voltar no tempo?
meus_interesses = [
    "residuo de saude",
    "residuo hospitalar",
    "pgrss",
    "lixo infectante",
    "coleta de lixo",
    "transporte de residuos",
    "serviço",
    "servicos",
    "caneta",
    "tratamento de efluentes"
]

# --- 2. PREPARAÇÃO ---
def limpar_texto(texto):
    if not texto: return ""
    nfkd = unicodedata.normalize('NFD', texto)
    sem_acento = "".join([c for c in nfkd if not unicodedata.category(c).startswith('M')])
    return sem_acento.lower()

data_hoje = date.today()
data_limite = data_hoje - timedelta(days=dias_atras) # Data de corte (editais mais velhos que isso param o loop)

# Datas formatadas para a API (YYYYMMDD)
str_hoje = data_hoje.strftime('%Y%m%d')
str_inicio = data_limite.strftime('%Y%m%d')

modalidades = [6, 8, 13] # 6=Pregão, 8=Dispensa, Concorrência (Coisas grandes, obras, engenharia pesada)
url = "https://pncp.gov.br/api/consulta/v1/contratacoes/publicacao"

termos_limpos = [limpar_texto(t) for t in meus_interesses]

print(f"--- RASTREADOR PROFISSIONAL (Modo Paginação) ---")
print(f"📅 Período: {data_limite.strftime('%d/%m/%Y')} até hoje.")
print(f"🔎 Termos: {meus_interesses}")
print("--------------------------------------------------")

total_geral = 0

# --- 3. O LOOP MÁGICO ---
for modalidade in modalidades:
    nome_mod = "Pregão" if modalidade == 6 else "Dispensa"
    print(f"\n>>> Iniciando busca em {nome_mod}...")
    
    pagina_atual = 1
    continuar_buscando = True
    itens_processados_modalidade = 0
    
    while continuar_buscando:
        # A gente pede página por página
        params = {
            "dataInicial": str_inicio,
            "dataFinal": str_hoje,
            "codigoModalidadeContratacao": modalidade,
            "pagina": str(pagina_atual),
            "tamanho": "50" # Tentamos 50, se vier 10, o loop cuida do resto
        }

        try:
            response = requests.get(url, params=params)
            
            if response.status_code == 200:
                dados = response.json()
                lista = dados.get('data', [])
                
                if not lista:
                    print(f"   (Fim das páginas para {nome_mod})")
                    break # Sai do loop se não vier nada
                
                # Processa os itens dessa página
                for item in lista:
                    # Verifica a data do item pra ver se não é muito velho
                    data_publicacao_str = item.get('dataPublicacaoPncp', '')[:10]
                    try:
                        data_pub_obj = datetime.strptime(data_publicacao_str, '%Y-%m-%d').date()
                        # Se o edital for mais velho que nosso limite, PARA TUDO nessa modalidade
                        if data_pub_obj < data_limite:
                            continuar_buscando = False
                            break
                    except:
                        pass # Se der erro na data, ignora e segue

                    # Lógica de busca de termos
                    objeto_real = item.get('objeto', '')
                    objeto_limpo = limpar_texto(objeto_real)
                    
                    for termo in termos_limpos:
                        if termo in objeto_limpo:
                            total_geral += 1
                            orgao = item.get('orgaoEntidade', {}).get('razaoSocial', 'Desconhecido')
                            valor = item.get('valorTotalEstimado', 0)
                            print(f"\n🔥 ACHAMOS! ({nome_mod})")
                            print(f"📅 Data: {datetime.strptime(data_publicacao_str, '%Y-%m-%d').strftime('%d/%m/%Y')}")
                            print(f"🏢 Órgão: {orgao}")
                            print(f"📝 Objeto: {objeto_real}")
                            print(f"💰 Valor: R$ {valor:,.2f}" if valor else "💰 Valor: Sigiloso")
                            print(f"🔗 Link: https://pncp.gov.br/app/editais/{item.get('id')}/{item.get('anoCompra')}/{item.get('sequencialCompra')}")
                            print("-" * 30)
                            break 
                
                itens_processados_modalidade += len(lista)
                print(f"   ... Página {pagina_atual} processada ({itens_processados_modalidade} itens verificados até agora)")
                
                pagina_atual += 1 # Vai para a próxima página
                time.sleep(0.5)   # Pausa de meio segundo pra não travar a API (boas práticas)
                
            else:
                print(f"Erro na API: {response.status_code}")
                break

        except Exception as e:
            print(f"Erro de conexão: {e}")
            break

print(f"\n=== RESUMO ===")
print(f"🚀 Total de oportunidades encontradas: {total_geral}")

