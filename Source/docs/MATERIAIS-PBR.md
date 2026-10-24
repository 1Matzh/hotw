# Materiais PBR — 0.4.0

Os nove personagens, incluindo Ayrton Senna e ROBOCOP de taikoro3, usam materiais PBR 1.5. A conversão preserva as malhas, o esqueleto, os contatos de mãos/pés, a visibilidade e os dois grupos de personalização de cor.

O pacote já inclui as texturas DDS preparadas pelo TextureCooker do jogo, evitando recompilar essas texturas durante a seleção dos personagens.

As fontes PBR usam dimensões em potências de dois, com mínimo de 16 pixels por eixo. Texturas originais fora desse padrão são reamostradas preservando as coordenadas UV; os mapas de opacidade seguem o mesmo tamanho do albedo correspondente.

Tecidos, pele, olhos e metal recebem tratamentos próprios. Os mapas ORM explicitamente identificados são separados em oclusão, rugosidade e metalicidade. Materiais com recortes recebem mapa de opacidade separado. Normais em espaço de objeto não são usadas como normais tangentes.

O recorte por alfa segue o indicador do material no KN5, em vez de tratar qualquer alfa do albedo como transparência. Isso mantém a roupa e as luvas do Senna opacas. No cabelo da Rinoa, as faces internas e externas têm culling separado, e a casca de reflexão que repete exatamente a geometria externa fica invisível no PBR; o material físico já inclui essa reflexão, evitando z-fighting. As luvas do piloto original usam normal map com intensidade reduzida.

Camadas de origem completamente transparentes, como a máscara sobre a boca da Ada, continuam invisíveis. A pele usa rugosidade alta sem mapas de metalicidade/rugosidade que produzam brilho molhado. A ligação entre mangas e luvas de Senna e Robocop recebe pesos contínuos na região do punho, preservando a pose neutra. As placas das botas do Robocop acompanham o tornozelo como peças rígidas, separadas da extensão da canela. Nenhum osso novo é acrescentado.

## Texturas no ZIP

O pacote normal passou de 240.511.009 para aproximadamente 166.096.087 bytes, redução de 31%. Essa é uma redução do arquivo distribuído; não representa uma medição de ganho de FPS.

O jogo renderiza diretamente os DDS preparados. Os PNGs de normal, oclusão e outros mapas auxiliares ficam como fontes de desenvolvimento e são excluídos do ZIP. Somente os PNGs de albedo usados pela edição de cores são mantidos no pacote, pois o processamento de pixels usa `GBitmap`. As imagens da interface também permanecem.

`Source/package-layout.json` registra as exclusões e os JSONs de distribuição com referências DDS. A build verifica o hash dos materiais originais antes de aplicar essas referências, recusando um layout desatualizado. Os arquivos-fonte do projeto são preservados.

O T-800 usa metalicidade 1 e rugosidade 0,2, com o albedo em tons de cinza na oclusão. A emissão vermelha é limitada à máscara dos LEDs dos olhos, preservando o metal ao redor. A armadura do Robocop é metálica; rosto, olhos e luvas recebem materiais separados.

Referências do formato: [materiais 1.5](https://docs.beamng.com/modding/materials/materials_1.5/), [materiais de veículos](https://documentation.beamng.com/modding/materials/vehicle/typicalmaterials/).

## Uso normal

Instale `Dist/hotw-0.4.0.zip`. A seleção de personagens e as cores continuam no menu Character. Os ajustes pessoais de corpo, mãos e pés continuam com prioridade sobre os padrões incluídos.

## Manutenção

`Source/tools/export_character_pbr.py` converte os materiais. Os JSONs em `Source/assets/character_materials_legacy/` são fontes da conversão e continuam necessários para reconstruir os materiais; não fazem parte do mod instalado.

Após exportar texturas novas, carregue os personagens no jogo e execute `Source/tools/collect_character_pbr_cooked.py CAMINHO_DA_USERFOLDER`. A ferramenta copia somente os DDS dos personagens e verifica as dimensões.

```powershell
python Source/tools/prepare_runtime_package.py
& Source/tools/Build.ps1
```

`Source/tests/test_character_pbr.py` verifica os nove personagens, mapas, recortes, emissão dos olhos, separação entre metal e pele e correspondência com as fontes. `test_runtime_package.py` verifica as dependências do ZIP distribuído.

A infraestrutura da edição de vídeo foi retirada após o lançamento. As 80 imagens finais e os textos em inglês foram preservados em `Media/Video-Assets-0.4.0-2026-10-24.zip`.
