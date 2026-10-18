# Cores dos personagens — 0.3.0

A aba Character tem dois controles independentes: **Clothing & accessories** e **Skin & hair**. Basta escolher uma cor no círculo, ajustar **Brightness** se quiser e clicar em **Apply color** para aplicar e salvar. **Original** restaura somente o grupo escolhido. As setas do teclado também operam o círculo. Arrastar os controles não grava configurações nem gera texturas.

Há um único comportamento de edição: a cor escolhida tinge o grupo, inclusive áreas cinzas, preservando os detalhes da textura. Não há seletor de efeito nem valores técnicos de matiz/intensidade na interface. O canal alpha, os mapas normais e as demais propriedades do material permanecem iguais.

As escolhas ficam em `settings/hotw/character.json`, no campo `colors.<characterId>`, junto da seleção do personagem. Cada grupo registra `hue`, `strength`, `lightness` e `mode`. Novas edições usam internamente `mode: colorize`. Preferências anteriores em `mode: hue` continuam sendo carregadas sem mudar a aparência; editar o seletor passa a usar o comportamento único. Trocar de personagem preserva essas escolhas e os demais campos do arquivo. Wheels, pedals e interface não são regravados. Configurações antigas sem `colors` usam a aparência original.

## Separação dos materiais

`hotw/characterColors.json` define explicitamente a qual grupo cada material pertence. O catálogo é preparado por `Source/tools/export_character_colors.py`. Materiais não listados ficam originais. Olhos e dentes foram deixados fora dos grupos; Dummy Robot e T-800 não têm um grupo de pele/cabelo.

A classificação considera a parte visual, não o nome da textura. No Brian, mãos e roupa usam o mesmo atlas, mas materiais diferentes: cada material recebe a versão do seu próprio grupo. Na Ada, o material de roupa é separado do material de pele dos braços. Isso evita tingir a pele ao mudar a roupa sem exigir uma máscara aproximada por cor de pixel.

Para um novo personagem, revisar os materiais de roupa, acessórios, pele e cabelo e acrescentar a classificação ao exportador. Se uma única superfície/material misturar pele e tecido, preparar uma separação de material ou uma máscara UV antes de incluí-la: a classificação atual não separa pixels de um mesmo material por heurística. Não recolorir mapas normais ou especulares.

## Aplicação e temporários

`colorMath.lua` realiza a transformação HSL sobre os pixels originais. `characterColors.lua` processa as texturas em etapas, com orçamento de aproximadamente 3 ms de processamento por update; carregamento, codificação PNG e recarga nativa de material são operações indivisíveis e podem levar mais tempo. Os controles ficam desabilitados durante a aplicação, sem texto ou porcentagem de progresso. Depois de terminar, não existe trabalho de recoloração por frame.

Somente as texturas dos grupos alterados são geradas em `temp/hotw/appearance/`. O nome identifica personagem, grupo, fonte e parâmetros, evitando imagens antigas no cache nativo. Durante a preparação, a aparência anterior continua em uso. Após publicar a nova aparência, os arquivos substituídos são removidos. Trocar/descarregar o personagem restaura seus materiais e limpa os PNGs privados; as cores salvas são regeneradas quando necessárias. Não há cópias novas de malha, esqueleto ou animação.

Falhas de processamento mantêm a aparência anterior. Falhas na recarga/salvamento restauram os materiais e o arquivo de configurações anterior. A limpeza só considera nomes HOTW reconhecidos na pasta privada; não remove texturas originais ou arquivos de outros mods.

## Validação

`test_character_colors.py` compara 1.000 transformações com `colorsys`, verifica os sete catálogos, separação de atlas compartilhado, preservação de alpha, tarefas assíncronas, recuperação de falha de Save, limites de arquivos, restauração independente e recarga. `test_characters.py` cobre seleção e manutenção das preferências de aparência. `test_idle_reporting.py` verifica ausência de gravações periódicas.

No BeamNG: `build_hand_anchor_validation.py ARQUIVO.zip --character-colors`, depois `Run-HandAnchorValidation.ps1 -Variant 0.3.0-character-colors-final`. O pacote de teste fica separado e o runner restaura a instalação e as configurações pessoais. Testa a aparência original e Brian, os dois grupos, restauração, PNGs/alpha nativos, recarga das preferências, reset sem reconstrução, controles e Apply na interface real. A revisão visual final dos sete modelos permanece com o autor.


Validação nativa final: `Source/experiments/hand-anchor-0.3.0-character-colors-ui-check-20261017-131341/result.json`, com `success: true`. Inclui o clique em Apply, dois círculos independentes, teclado, luminosidade, comparação dos pixels PNG/alpha e recarga das configurações. Houve um único PNG do Brian ao final, sem reconstrução durante recoloração/reset e sem alterações em wheels/pedals/interface. O teste restaurou o ZIP e os settings anteriores.
