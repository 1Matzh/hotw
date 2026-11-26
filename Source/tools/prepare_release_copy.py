# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Release UI translations and concise contributor/removal instructions."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];SOURCE=ROOT/'Source'
p=SOURCE/'localization/hub_addon.tsv';rows=p.read_text(encoding='utf-8').splitlines()
rows=[r for r in rows if not r.startswith('Install the separate HOTW Hub addon ZIP')]
rows.extend([
'Download the HOTW Hub addon from GitHub Releases, install its ZIP in the BeamNG mods folder, and restart the game.|Lade das HOTW Hub-Addon von GitHub Releases herunter, installiere die ZIP im BeamNG-Mods-Ordner und starte das Spiel neu.|Descarga el complemento HOTW Hub desde GitHub Releases, instala el ZIP en la carpeta mods de BeamNG y reinicia el juego.|Téléchargez l’extension HOTW Hub sur GitHub Releases, installez le ZIP dans le dossier mods de BeamNG et redémarrez le jeu.|GitHub ReleasesからHOTW Hubアドオンをダウンロードし、ZIPをBeamNGのmodsフォルダーに入れてゲームを再起動してください。|GitHub Releases에서 HOTW Hub 애드온을 다운로드하고 ZIP을 BeamNG mods 폴더에 설치한 후 게임을 다시 시작하세요.|Pobierz dodatek HOTW Hub z GitHub Releases, umieść ZIP w folderze mods BeamNG i uruchom grę ponownie.|Baixe o addon HOTW Hub no GitHub Releases, instale o ZIP na pasta mods do BeamNG e reinicie o jogo.|Скачайте дополнение HOTW Hub в GitHub Releases, установите ZIP в папку mods BeamNG и перезапустите игру.|从 GitHub Releases 下载 HOTW Hub 附加组件，将 ZIP 安装至 BeamNG 的 mods 文件夹后重启游戏。|從 GitHub Releases 下載 HOTW Hub 附加元件，將 ZIP 安裝至 BeamNG 的 mods 資料夾後重新啟動遊戲。',
'Open GitHub|GitHub öffnen|Abrir GitHub|Ouvrir GitHub|GitHubを開く|GitHub 열기|Otwórz GitHub|Abrir GitHub|Открыть GitHub|打开 GitHub|開啟 GitHub',
'Update addon|Addon aktualisieren|Actualizar complemento|Mettre à jour l’extension|アドオンを更新|애드온 업데이트|Zaktualizuj dodatek|Atualizar addon|Обновить дополнение|更新附加组件|更新附加元件',
'The addon download has opened. Replace the previous addon ZIP in your mods folder and restart BeamNG.drive.|Der Addon-Download wurde geöffnet. Ersetze die vorherige Addon-ZIP im Mods-Ordner und starte BeamNG.drive neu.|Se abrió la descarga del complemento. Sustituye el ZIP anterior en la carpeta mods y reinicia BeamNG.drive.|Le téléchargement de l’extension est ouvert. Remplacez l’ancien ZIP dans le dossier mods et redémarrez BeamNG.drive.|アドオンのダウンロードを開きました。modsフォルダー内の古いアドオンZIPを置き換え、BeamNG.driveを再起動してください。|애드온 다운로드를 열었습니다. mods 폴더의 이전 애드온 ZIP을 교체하고 BeamNG.drive를 다시 시작하세요.|Otwarto pobieranie dodatku. Zastąp poprzedni ZIP w folderze mods i uruchom ponownie BeamNG.drive.|O download do addon foi aberto. Substitua o ZIP anterior do addon na pasta mods e reinicie o BeamNG.drive.|Открыта загрузка дополнения. Замените прежний ZIP дополнения в папке mods и перезапустите BeamNG.drive.|已打开附加组件下载。请替换 mods 文件夹中的旧附加组件 ZIP，然后重启 BeamNG.drive。|已開啟附加元件下載。請替換 mods 資料夾中的舊附加元件 ZIP，並重新啟動 BeamNG.drive。'
])
p.write_text('\n'.join(rows)+'\n',encoding='utf-8')
p=ROOT/'README.md';text=p.read_text(encoding='utf-8')
if '## Pedidos de remoção de personagens'not in text:text+='\n## Pedidos de remoção de personagens\n\nSe você é proprietário de um personagem do catálogo e deseja sua remoção, entre em contato com [1Matzh no fórum do BeamNG.drive](https://www.beamng.com/members/1matzh.835029/).\n'
p.write_text(text,encoding='utf-8')
work=ROOT/'temp/release-1.0';text=(work/'remote-character-readme.md').read_text(encoding='utf-8')
text=text.replace('256 × 256 portrait','1024 × 1024 portrait')
text=text.replace('Use an existing character as a reference for the bone names, bind pose, mesh metadata, foot contacts, and material layout.','Use an updated character as a reference. The deformation rig is `hotw-humanoid-v4`: 74 runtime nodes, with IDs `hotw_v4_0` through `hotw_v4_73`. Preserve that bind pose and use `skeletonProfile: "hotw-humanoid-v4"` and `boneCount: 74` in `fullbody.json`. Include matching mesh metadata, foot contacts, and material layout.')
if '## Character removal requests'not in text:text+='\n## Character removal requests\n\nIf you own a character included in this catalog and would like it removed, please contact [1Matzh on the BeamNG.drive forum](https://www.beamng.com/members/1matzh.835029/).\n'
(work/'character-readme.md').write_text(text,encoding='utf-8')
print('Release copy and translations prepared')
