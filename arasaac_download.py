import io
import os
from concurrent.futures import ThreadPoolExecutor

import requests
from PIL import Image


# Adicione esta configuração no topo
RESIZE_TO = (80, 80)  # Largura, Altura em pixels

# Configurações baseadas na sua doc v1
BASE_URL = "https://api.arasaac.org/v1/pictograms"
LANG = "br"
# O servidor de imagens estáticas NÃO usa o idioma na URL
DOWNLOAD_URL = "https://static.arasaac.org/pictograms" 
TARGET_DIR = "./assets/arasaac_icons"
MAX_WORKERS = 8 

if not os.path.exists(TARGET_DIR):
    os.makedirs(TARGET_DIR)

def get_safe_name(picto):
    """Extrai o nome tratando a estrutura da v1."""
    # Na v1, keywords costuma ser uma lista de strings ou objetos
    keywords = picto.get('keywords', [])
    
    if keywords:
        # Tenta pegar o campo 'keyword' se for um objeto, senão pega a string
        first = keywords[0]
        name = first.get('keyword', '') if isinstance(first, dict) else str(first)
        
        # Limpeza para evitar erros de sistema de arquivos
        safe_name = "".join([c for c in name if c.isalnum() or c in (' ', '-', '_')]).strip()
        return safe_name.replace(' ', '_') if safe_name else str(picto['_id'])
    
    return str(picto['_id'])


def download_single_image(data):
    picto_id, name = data
    filename = f"{picto_id}_{name.replace(' ', '_')}.png"
    file_path = os.path.join(TARGET_DIR, filename)
    
    if os.path.exists(file_path):
        return

    file_url = f"{DOWNLOAD_URL}/{picto_id}/{picto_id}_500.png"
    try:
        response = requests.get(file_url, timeout=15)
        if response.status_code == 200:
            # --- LINHAS DE CONVERSÃO/REDIMENSIONAMENTO ---
            img = Image.open(io.BytesIO(response.content)) # Abre a imagem da memória
            img = img.resize(RESIZE_TO, Image.LANCZOS)     # Redimensiona com alta qualidade
            img.save(file_path, "PNG")                     # Salva o arquivo pequeno
            # ---------------------------------------------
        else:
            print(f"Erro {response.status_code} no ID {picto_id}")
    except Exception as e:
        print(f"Falha no ID {picto_id}: {e}")

def main():
    print(f"Conectando à API v1 (Idioma: {LANG})...")
    try:
        # Rota para pegar todos os pictogramas da v1
        api_url = f"{BASE_URL}/all/{LANG}"
        response = requests.get(api_url, timeout=30)
        response.raise_for_status()
        
        pictos = response.json()
        print(f"Lista obtida! Processando {len(pictos)} itens...")
        
        # Prepara a lista de IDs e Nomes
        ids_names = [(p['_id'], get_safe_name(p)) for p in pictos]
        
        print(f"Iniciando download com {MAX_WORKERS} conexões paralelas...")
        with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
            executor.map(download_single_image, ids_names)

    except Exception as e:
        print(f"Erro ao buscar lista da API: {e}")

    print("\nProcesso finalizado. Verifique a pasta:", TARGET_DIR)

if __name__ == "__main__":
    main()
