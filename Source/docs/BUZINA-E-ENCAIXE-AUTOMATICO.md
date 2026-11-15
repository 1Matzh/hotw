# Buzina e ajustes das mãos — 0.6.0 beta

Arquivo de autoria: `Source/animations/HOTW_Horn/HOTW_Horn_Right_Hand.blend`.

A Action usa a mão direita. Frame 1: volante; frame 16: pressionar a buzina; frame 35: retorno ao volante. O jogo mantém o frame 16 enquanto o sinal `horn` do veículo estiver ativo. Toques breves completam o gesto; o retorno usa o trecho dos frames 16 a 35, com duração ampliada proporcionalmente. Se houver outro toque durante o retorno, a mão inverte esse mesmo trecho a partir da pose atual para pressionar novamente, sem esperar voltar ao volante. A opção **Horn animation**, em Character → Animation → Driving, permite desativá-la.

Use G/R em `CTRL_Hand.R` e G no controle `CTRL_Elbow.R`; os dedos também permitem posição e rotação. Grave as alterações nos keyframes e salve o arquivo. O criador não sobrescreve arquivos existentes. Para reimportar, execute `Source/tools/export_horn_animation.py` pelo Blender em background e valide com `Source/tests/validate_horn_authoring_blend.py`. As texturas estão empacotadas; nenhum arquivo de animação anterior foi modificado.

O sinal da buzina usa um prop invisível sem movimento, gravável pelo replay, sem alterar entrada, som ou física do veículo. A pose é adaptada entre a mão calibrada e o centro do volante atual. Pausa e mudança de posição no replay não deixam um gesto antigo preso. Editores suspendem a animação.

Volantes e alavancas usam apenas sua própria configuração salva ou o preset específico incluído. Sem configuração, os ajustes ficam zerados como antes; não há referência genérica do ETK nem busca automática por contatos na geometria. O helper de encaixe automático foi retirado do pacote. Os ajustes pessoais existentes são preservados.

**Hand closure**, em Hands → Setup, abre/fecha os dedos da mão selecionada. O mesmo controle aparece ao selecionar a alavanca. Zero mantém a pose original; valores negativos abrem e positivos fecham. O ajuste usa as articulações dos dedos, preserva seus comprimentos e não desloca o pulso. As curvas vêm do arquivo `HOTW_Hand_Closure.blend`, incluindo a chave intermediária do frame 68 no volante. As Actions de volante e de alavanca esquerda/direita são exportadas separadamente para `hand-closure.json`; não há correção procedural por cima das poses editadas. As mãos esquerda/direita do volante e a pegada da alavanca são independentes, seguem Salvar/Cancelar/Restaurar e ficam no arquivo de configurações existente. A animação de paddle e o contato da buzina mantêm suas poses próprias.

Ao ativar/desativar o HOTW, o cache de JBeam é invalidado uma vez e somente veículos com ocupantes substituídos precisam recarregar. Ao desativar, as malhas oficiais são restauradas e o sistema nativo de ocupantes sincroniza sua visibilidade após a reconstrução do veículo, sem precisar apertar R; ao ativar, a substituição volta. Se o repositório descarregar a extensão antes de concluir a reconstrução, uma resposta da ponte nativa termina a sincronização quando a VM do veículo estiver pronta. A restauração em replay aguarda o fim da reprodução para preservar seu estado.

## Validação

- Blender: 69 poses avaliadas, IK sem stretching, comprimento dos dedos/polegar, helper do antebraço, controles editáveis, endpoints idênticos e oito arquivos `.blend` anteriores preservados por SHA-256.
- LuaJIT: 621 poses retargetadas, tamanhos de corpo/mãos, inclinação do volante, contato e retorno, mão esquerda/corpo preservados; pressão contínua, toque breve, editores, pausa, troca de veículo e seeks de replay.
- Mãos sem configuração: ajustes zerados nas duas mãos, ausência de leitura/conversão de geometria e prioridade de presets específicos e ajustes pessoais.
- Fechamento: 303 frames avaliados diretamente no Blender e 396 poses com as duas mãos e três tamanhos, comprimentos rígidos, zero idêntico ao original, punho/corpo preservados, fechamento separado na alavanca e prioridade dos gestos de paddle/buzina. Persistência dos ajustes por mão, limites inválidos e Salvar/Cancelar/Restaurar.
- Interface: templates Vue reais dos dois editores, sliders independentes e troca volante/alavanca no navegador; ícones nativos dos títulos usam a mesma largura e tamanho de fonte dos demais.
- A validação nativa restaura os pacotes e preferências anteriores. O pacote de produção não inclui o harness.

Evidências em `Source/experiments/horn-authoring/summary.json`, `native-result.json`, `validation.json` e `contact-preview.png`.

Os testes atuais do encaixe e da restauração estão em `Source/experiments/hand-refinement/native-result.json` e `native.log`.

No teste nativo isolado do HOTW, o motorista oficial voltou com alpha 1 ao desligar pelo toggle e pelo repositório, sem reset manual. Com o RLS ativo, seu `overhaul/vehicles/passengerOccupants.lua` oculta o motorista em outro callback depois da restauração. Essa política de outro mod foi preservada; o diagnóstico está em `rls-visibility-probe.json`.

Reimportação das mãos: execute `Source/tools/export_hand_closure.py` pelo Blender em background. A exportação e as validações leem os arquivos editados sem salvá-los. O frame 51 do volante preserva a referência neutra; as alavancas também aceitam uma pegada central editada nesse frame, aplicada gradualmente durante o alcance. A buzina usa o intervalo real da Action (1–35), mesmo quando o fim da cena ainda estiver no 31.

O gesto de paddle dura 420 ms, com entrada de 120 ms e saída de 140 ms para misturar a pegada configurada com a animação própria. O pulso permanece no volante. Na alavanca, a transição mantém as falanges unidas, preservando as rotações editadas. O arquivo de autoria foi corrigido nas duas Actions de alavanca; as curvas do volante, incluindo o frame 68, foram preservadas integralmente.

Validação dessa correção: 303 frames no Blender, sem espaço entre articulações nas poses de alavanca; 54 casos de paddle e 270 casos de transição para a alavanca. No jogo, ambas as mãos foram testadas com fechamento de 100%, movimento independente dos paddles e retorno completo. Evidências em `Source/experiments/hand-closure-authoring/joint-gap-repair.json`, `transition-continuity.json` e `Source/experiments/horn-authoring/native-result.json`.

**Head follows camera** continua mirando a posição da câmera nos modos externos e nos passageiros. **Follow first-person view** é uma opção independente e exclusiva do motorista, que acompanha a direção da visão na câmera do motorista. Ambas respeitam os limites da cabeça e a opção de olhar nivelado; a animação dos olhos pode ser desligada separadamente.

Follow first-person view vem ativada por padrão. Um valor `false` salvo explicitamente continua sendo respeitado. Leg posture e Leg extension têm ícones distintos, na mesma grade e espessura dos demais ícones da interface.

**Leg extension** fica em Body → Leg posture e pertence a `body.json`, dentro da entrada do veículo. Apply fora do editor salva esse campo para o veículo atual; durante a edição, mantém a prévia até Salvar ou Cancelar. Veículos que compartilham um volante continuam com extensões independentes. O antigo campo global de Animation não controla mais as pernas.

O alinhamento final dos antebraços mantém o osso intermediário na linha cotovelo–pulso e acompanha a torção da mão usando a orientação de bind. Ele é aplicado ao volante, paddles, alavancas e buzina, depois dos limites de alcance, preservando as posições do cotovelo, do pulso e dos dedos. O cache é preparado uma vez por bind, sem recarregar malhas ou arquivos por frame. As comparações de malha e validação estão em `Source/experiments/arm-alignment/`.

A rotação axial também é distribuída parcialmente para o braço, com compensação adicional limitada a 30° no ombro. Isso reduz a torção concentrada na costura do cotovelo. A comparação usa os vértices e pesos reais das duas mangas, incluindo os ombros, e preserva os contatos das mãos. Evidências em `Source/experiments/elbow-twist/validation.json` e nas imagens de comparação dessa pasta.
