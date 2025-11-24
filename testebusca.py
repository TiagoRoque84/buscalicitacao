import requests
from datetime import datetime, timedelta, date
import unicodedata
import time
import sys

# --- 1. CONFIGURAÇÕES ---
# Ajuste aqui para quantos dias quer buscar. 30 é o ideal para manter o radar ligado.
dias_atras = 30  

meus_interesses = [
    "residuo de saude",
    "residuo hospitalar",
    "pgrss",
    "lixo infectante",
    "coleta de lixo",
    "transporte de residuos",
    "tratamento de efluentes",
    "residuos perigosos"
]

# --- 2. PREPARAÇÃO ---
def limpar_texto(texto):
    if not texto: return ""
    nfkd = unicodedata.normalize('NFD', texto)
    sem_acento = "".join([c for c in nfkd if not unicodedata.category(c).startswith('M')])
    return sem_acento.lower()

data_hoje = date.today()
data_limite = data_hoje - timedelta(days=dias_atras) 

str_hoje = data_hoje.strftime('%Y%m%d')
str_inicio = data_limite.strftime('%Y%m%d')

# 6=Pregão (Serviços comuns), 8=Dispensa (Pequenos valores), 13=Concorrência (Grandes obras/serviços)
modalidades = [6, 8, 13] 
url = "https://pncp.gov.br/api/consulta/v1/contratacoes/publicacao"

termos_limpos = [limpar_texto(t) for t in meus_interesses]

print(f"\n--- 🤖 RASTREADOR DE LICITAÇÕES (V. Final) ---")
print(f"📅 Período: {data_limite.strftime('%d/%m/%Y')} até hoje")
print(f"🔎 Termos monitorados: {meus_interesses}")
print("💡 Dica: Pressione Ctrl + C a qualquer momento para parar.")
print("-" * 50)

total_geral = 0

# --- 3. O LOOP MÁGICO (BLINDADO) ---
try:
    for modalidade in modalidades:
        if modalidade == 6: nome_mod = "Pregão"
        elif modalidade == 8: nome_mod = "Dispensa"
        else: nome_mod = "Concorrência"

        print(f"\n>>> Iniciando busca em {nome_mod}...")
        
        pagina_atual = 1
        continuar_buscando = True
        itens_processados_modalidade = 0
        
        while continuar_buscando:
            params = {
                "dataInicial": str_inicio,
                "dataFinal": str_hoje,
                "codigoModalidadeContratacao": modalidade,
                "pagina": str(pagina_atual),
                "tamanho": "50"
            }

            try:
                response = requests.get(url, params=params)
                
                if response.status_code == 200:
                    dados = response.json()
                    lista = dados.get('data', [])
                    
                    if not lista:
                        print(f"   (Fim das páginas para {nome_mod})")
                        break 
                    
                    for item in lista:
                        # Verifica Data
                        data_publicacao_str = item.get('dataPublicacaoPncp', '')[:10]
                        try:
                            data_pub_obj = datetime.strptime(data_publicacao_str, '%Y-%m-%d').date()
                            if data_pub_obj < data_limite:
                                continuar_buscando = False
                                break
                        except:
                            pass 

                        # Verifica Termos
                        objeto_real = item.get('objeto', '')
                        objeto_limpo = limpar_texto(objeto_real)
                        
                        for termo in termos_limpos:
                            if termo in objeto_limpo:
                                total_geral += 1
                                orgao = item.get('orgaoEntidade', {}).get('razaoSocial', 'Desconhecido')
                                valor = item.get('valorTotalEstimado', 0)
                                
                                # Formatação da data para exibição
                                data_formatada = datetime.strptime(data_publicacao_str, '%Y-%m-%d').strftime('%d/%m/%Y')
                                
                                print(f"\n🔥 OPORTUNIDADE ENCONTRADA! ({nome_mod})")
                                print(f"📅 Data: {data_formatada}")
                                print(f"🏢 Órgão: {orgao}")
                                print(f"📝 Objeto: {objeto_real}")
                                print(f"💰 Valor: R$ {valor:,.2f}" if valor else "💰 Valor: Sigiloso")
                                print(f"🔗 Link: https://pncp.gov.br/app/editais/{item.get('id')}/{item.get('anoCompra')}/{item.get('sequencialCompra')}")
                                print("-" * 40)
                                break 
                    
                    itens_processados_modalidade += len(lista)
                    # Feedback visual simples (ponto a cada página pra não poluir)
                    print(f"   ... Página {pagina_atual} processada ({itens_processados_modalidade} itens)", end='\r')
                    
                    pagina_atual += 1 
                    time.sleep(0.3) 
                    
                else:
                    print(f"\nErro na API: {response.status_code}")
                    break

            except requests.exceptions.RequestException as e:
                print(f"\nErro de conexão temporário: {e}")
                time.sleep(2) # Espera um pouco e tenta de novo se cair a net

except KeyboardInterrupt:
    print("\n\n🛑 Operação interrompida por você. Finalizando com segurança...")

print(f"\n\n=== RESUMO FINAL ===")
print(f"🚀 Total de oportunidades encontradas: {total_geral}")
input("Pressione ENTER para fechar...")