import urllib.request
import os

# Utilizamos um mirror confiável do projeto ACBr pois o site da SEFAZ
# frequentemente bloqueia downloads automatizados ou altera os links.
base_url = "https://raw.githubusercontent.com/frones/ACBr/master/Exemplos/ACBrDFe/Schemas/NFe"

files_to_download = [
    "nfe_v4.00.xsd",
    "leiauteNFe_v4.00.xsd",
    "tiposBasico_v4.00.xsd",
    "xmldsig-core-schema_v1.01.xsd",
    "DFeTiposBasicos_v1.00.xsd"
]

print("Iniciando download dos schemas XSD...")
os.makedirs(os.path.join('app', 'xsd'), exist_ok=True)

try:
    for filename in files_to_download:
        url = f"{base_url}/{filename}"
        target_path = os.path.join('app', 'xsd', filename)
        print(f"Baixando {filename}...")
        urllib.request.urlretrieve(url, target_path)

    print("Download concluído com sucesso! Todos os arquivos .xsd estão na pasta app/xsd/.")
except Exception as e:
    print(f"Erro ao baixar: {e}")
