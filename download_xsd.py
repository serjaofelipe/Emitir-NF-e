import urllib.request
import zipfile
import io
import os
import ssl

url = "https://www.nfe.fazenda.gov.br/portal/exibirArquivo.aspx?conteudo=akib2DRpJN4="
headers = {'User-Agent': 'Mozilla/5.0'}

print("Iniciando download dos schemas XSD...")
req = urllib.request.Request(url, headers=headers)
context = ssl._create_unverified_context()

try:
    with urllib.request.urlopen(req, context=context) as response:
        zip_content = response.read()
        
    print("Download concluído. Extraindo para a pasta xsd/...")
    os.makedirs('xsd', exist_ok=True)
    
    with zipfile.ZipFile(io.BytesIO(zip_content)) as zip_ref:
        zip_ref.extractall('xsd')
        
    print("Extração concluída com sucesso! Todos os arquivos .xsd estão na pasta.")
except Exception as e:
    print(f"Erro ao baixar ou extrair: {e}")
