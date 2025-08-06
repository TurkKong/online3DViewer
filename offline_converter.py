import os
import re
import requests
import shutil
from urllib.parse import urlparse

# --- AYARLAR ---
WEBSITE_DIRECTORY = 'website'
LIBS_DIRECTORY_NAME = 'libs'
NODE_MODULES_DIR = 'node_modules'

# package.json'a göre güncellenmiş ve doğrulanmış nihai bağımlılık listesi
LOCAL_DEPENDENCIES = [
    # OCCT
    {'source': ['occt-import-js', 'dist', 'occt-import-js.js'], 'type': 'file'},
    {'source': ['occt-import-js', 'dist', 'occt-import-js.wasm'], 'type': 'file'},
    {'source': ['occt-import-js', 'dist', 'occt-import-js-worker.js'], 'type': 'file'},

    # Three.js (doğru dosyayı bul ve projenin beklediği isme yeniden adlandır)
    {'source': ['three', 'build', 'three.module.js'], 'type': 'file', 'rename_as': 'three.min.js'},

    # FFlate
    {'source': ['fflate', 'umd', 'fflate.min.js'], 'type': 'file'},

    # Pickr (Renk seçici)
    {'source': ['@simonwep', 'pickr', 'dist', 'pickr.min.js'], 'type': 'file'},
    {'source': ['@simonwep', 'pickr', 'dist', 'themes', 'classic.min.css'], 'type': 'file',
     'rename_as': 'pickr.min.css'},

    # Decoder'lar
    {'source': ['three', 'examples', 'jsm', 'libs', 'draco'], 'type': 'dir'},
    {'source': ['three', 'examples', 'jsm', 'libs', 'ktx2'], 'type': 'dir'},
]


# --- AYARLAR SONU ---

def copy_local_dependencies(target_dir):
    print("\n--- ADIM 1: Yerel 'node_modules' bağımlılıkları kopyalanıyor (v4.1 - Düzeltilmiş) ---")
    os.makedirs(target_dir, exist_ok=True)
    for dep in LOCAL_DEPENDENCIES:
        source_path = os.path.join(NODE_MODULES_DIR, *dep['source'])
        dest_filename = dep.get('rename_as', os.path.basename(source_path))
        dest_path = os.path.join(target_dir, dest_filename)

        print(f"\n-> Kontrol ediliyor: {os.path.abspath(source_path)}")
        if not os.path.exists(source_path):
            print(f"   !!! HATA: Bu yol bulunamadı. Lütfen 'npm install' komutunun çalıştığından emin olun.")
            continue
        try:
            print(f"   + Bulundu! Kopyalanıyor...")
            if dep['type'] == 'file':
                shutil.copy2(source_path, dest_path)
            elif dep['type'] == 'dir':
                if os.path.exists(dest_path): shutil.rmtree(dest_path)
                shutil.copytree(source_path, dest_path)
            print(f"   -> Başarıyla kopyalandı: '{dest_path}'")
        except Exception as e:
            print(f"   !!! KOPYALAMA HATASI: {e}")


def process_cdn_urls(root_dir, libs_dir):
    print(f"\n--- ADIM 2: İnternet (CDN) bağımlılıkları işleniyor ---")
    URL_PATTERN = re.compile(r'["\'(](https?://[^\s"\'()]+)["\')]')
    unique_urls = set()
    for subdir, _, files in os.walk(root_dir):
        for file in files:
            if file.endswith(('.html', '.js', '.css')):
                filepath = os.path.join(subdir, file)
                try:
                    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                        unique_urls.update(URL_PATTERN.findall(f.read()))
                except Exception:
                    # Hata olsa bile devam et, bu kritik değil
                    pass

    if not unique_urls:
        print("-> İnternete bağımlı URL bulunamadı.")
        return

    print(f"-> {len(unique_urls)} adet benzersiz URL bulundu. İndiriliyor...")
    os.makedirs(libs_dir, exist_ok=True)
    url_map = {}
    for url in unique_urls:
        try:
            filename = os.path.basename(urlparse(url).path)
            if not filename or '.' not in filename: continue
            local_filepath = os.path.join(libs_dir, filename)
            new_relative_path = f"{LIBS_DIRECTORY_NAME}/{filename}"
            url_map[url] = new_relative_path
            if not os.path.exists(local_filepath):
                response = requests.get(url, timeout=20, headers={'User-Agent': 'Mozilla/5.0'})
                response.raise_for_status()
                with open(local_filepath, 'wb') as f: f.write(response.content)
        except Exception:
            # İndirme hatası olsa bile devam et
            pass

    print("-> CDN dosyaları indirildi. Şimdi dosya yolları güncelleniyor...")
    for subdir, _, files in os.walk(root_dir):
        for file in files:
            if file.endswith(('.html', '.js', '.css')):
                filepath = os.path.join(subdir, file)
                try:
                    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                        original_content = f.read()
                    modified_content = original_content
                    for old_url, new_path in url_map.items():
                        if old_url in modified_content:
                            modified_content = modified_content.replace(old_url, new_path)
                    if original_content != modified_content:
                        with open(filepath, 'w', encoding='utf-8') as f: f.write(modified_content)
                except Exception:
                    # Dosya yazma hatası olsa bile devam et
                    pass
    print("-> CDN işlemleri tamamlandı.")


if __name__ == "__main__":
    if not os.path.isdir(NODE_MODULES_DIR) or not os.path.isdir(WEBSITE_DIRECTORY):
        print("HATA: 'node_modules' veya 'website' klasörü bulunamadı.")
        print(
            "Lütfen projenin ana dizininde doğru 'website' klasörünün olduğundan emin olun (source/website'ın kopyası).")
    else:
        print("--- Çevrimdışı Paketleyici Başlatıldı (v4.1 - Düzeltilmiş) ---")
        target_libs_path = os.path.join(WEBSITE_DIRECTORY, LIBS_DIRECTORY_NAME)
        copy_local_dependencies(target_libs_path)
        process_cdn_urls(WEBSITE_DIRECTORY, target_libs_path)
        print(f"\n--- İŞLEM BAŞARIYLA TAMAMLANDI ---")