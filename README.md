# Hands on the Wheel

Mod beta para adicionar um motorista completo, com corpo no banco e mãos acompanhando o volante em qualquer câmera do BeamNG.drive. A visibilidade de corpo, cabeça, braços e mãos pode ser ajustada no menu.

Ao sair do veículo para caminhar, o motorista fica oculto até entrar novamente. A edição usa a câmera escolhida pelo jogador, sem reposicioná-la automaticamente. Os ajustes seguem o referencial frontal do volante, com controles separados de profundidade e twist. A animação de direção repete o ciclo a cada 360° e não impõe um limite de voltas; o ângulo disponível depende do veículo e da configuração de direção do jogo.

**Estado:** 0.4.0 beta em desenvolvimento — seleção de personagens, IK e ajustes por volante em **Pausa → Mods → HOTW Settings**. Abas Body, Hands, Feet, Character e Debug, com prévia contínua e perfis salvos pelo jogador. O corpo mantém a referência rígida da cabine, enquanto as mãos acompanham o volante mesmo após deslocamento ou inclinação da coluna. As mangas permanecem ligadas ao tronco e podem esticar. O reset reutiliza o modelo; não há envio de polígonos por frame.

Comece em **Body** para posicionar o motorista e depois ajuste cada mão em **Hands**. Ative **Editing mode**, junto da grade: os controles de calibração ficam desativados até a edição começar. Carregamento, aplicação, salvamento e erros aparecem nas notificações do jogo, sem mensagens de processamento no menu. O slider **Elbow bend** ajusta o afastamento dos ombros em relação ao volante; valores negativos afastam os ombros e valores maiores os aproximam do volante, respeitando o alcance dos braços. Arrastar esse slider não refaz a animação: clique em **Apply** para ver o resultado e depois em **Save** para gravar. **Cancel** descarta as alterações. Visibilidade e debug podem ser usados sem ativar a edição.

O motion blur ainda pode borrar mãos e braços durante o movimento. Quando ele está ativo com intensidade maior que zero, o mod mostra uma notificação com o título **Hands on the Wheel: Warnings** no jogo, sugerindo desativá-lo ou reduzir sua intensidade em **Options → Graphics**. O mod não altera as opções gráficas automaticamente nem repete a notificação a cada troca de carro ou mapa.

Os seis personagens adicionais são modelos de taikoro3, com uso autorizado conforme informado por 1Matzh. Os nomes e créditos estão em `Source/assets/ac_characters/info.txt` e no catálogo do mod. O protótipo animado anterior permanece em Source/experiments, fora do pacote instalado.

A aba **Character** permite escolher entre o piloto original e os seis modelos adicionais, com imagens dos próprios modelos e destaque da seleção. A escolha é salva em `settings/hotw/character.json`; os ajustes de volante, pedais e visibilidade continuam independentes. Todas as opções usam o mesmo rig, animação, IK e regras de primeira pessoa. Somente o modelo escolhido é importado como personagem. A aba também permite mudar as cores de roupas/acessórios e pele/cabelo separadamente.

A 0.3.0 inclui as otimizações de desempenho da 0.2.1: menos tabelas temporárias nos cálculos de pose, caches dos pedais e debug/diagnóstico sob demanda, sem reduzir a frequência da animação. Relatórios de suporte podem ser gravados explicitamente com `extensions.hotw.writeRenderDiagnostics()` no console Lua GE; o jogo normal não grava esses relatórios periodicamente.

O ajuste de Body usa uma referência independente das mãos: mover ou girar o corpo mantém os contatos no volante, inclusive ao editar e salvar as mãos depois. Essa correção também faz parte da 0.2.2; detalhes e validação em [mãos e corpo](Source/docs/MAOS-E-CORPO-0.2.2.md).

**Elbow width**, em Body → Setup, abre ou fecha os cotovelos com indicação percentual, assim como Elbow bend. O ajuste é independente de Elbow bend e Natural elbows, preserva ombros e mãos e usa porcentagens inteiras, sem sinal positivo. Arraste o slider e clique em Apply para visualizar; Save fica bloqueado enquanto houver largura ou bend pendente. Save grava a largura para o volante equipado; Cancel restaura o perfil anterior. Calibrações da beta 0.1.0 continuam com largura zero até o jogador alterá-la. A mudança de unidade exibida preserva o efeito dos valores já salvos.

A 0.4.0 acrescenta animações de troca por paddles e alavanca, com retorno suave ao volante. O IK acompanha a referência viva da alavanca quando disponível, e mudanças entre P/R/N/D também acionam o gesto. [Comportamento e testes](Source/docs/TROCA-DE-MARCHA-0.4.0.md).

Em **Hands → Setup → Editing target**, o jogador escolhe Steering wheel ou Gear lever e ajusta posição e rotação da pegada. **Save** grava em `settings/hotw/hands.json`, preservando os volantes. O Debug mostra o ponto de contato e se a alavanca tem configuração salva. Sem alavanca física identificada, o gesto de alavanca não acontece. **Body → Visibility** permite mostrar o motorista oficial e controlar tronco e pernas separadamente; **Body → Animation** controla o movimento da cabeça.

O cabeçalho, as abas e os atalhos de seção permanecem visíveis enquanto o conteúdo rola. Os atalhos usam os títulos reais de cada aba, inclusive Position/Rotation conforme o modo e Characters/Colors em Character. Editing target fica disponível durante a edição; alternar volante/alavanca preserva a posição do menu e reutiliza a sessão do volante. Cada Save grava somente o alvo em edição. A calibração da alavanca é independente para as mãos esquerda e direita.

## Documentação

- [Pés nos pedais: postura, contatos e validação manual](Source/docs/PES-E-PEDAIS.md)

- [Como testar a versão atual](Source/docs/TESTE-0.3.0.md)
- [Arquitetura do corpo completo](Source/docs/FULL-BODY-EXPERIMENTAL.md)
- [Padrão de personagens, visibilidade e fechamento do pescoço](Source/docs/CHARACTERS-E-VISIBILIDADE.md)
- [Proposta, viabilidade e arquitetura](Source/docs/PROJETO.md)
- [Plano de protótipo e critérios de aceitação](Source/docs/VALIDACAO.md)
- [Lista dos volantes oficiais para calibração](Source/docs/VOLANTES.md)

## Organização

- `Source/`: código editável, perfis, documentação e ferramentas de build/instalação.
- `Dist/`: somente o ZIP do mod, gerado a partir de `Source/mod/`. Não editar diretamente.

Build: `powershell -ExecutionPolicy Bypass -File Source/tools/Build.ps1`

O ZIP inclui as calibrações padrão em `hotw/handsDefaults.json`. O jogador instala somente o ZIP: os ajustes feitos no menu continuam em `settings/hotw/hands.json` e têm prioridade por volante. A atualização do ZIP acrescenta ou atualiza os padrões para os volantes sem ajustes pessoais, sem copiar esses padrões para o arquivo do jogador. Reset usa o padrão incluído no mod; a alteração só é gravada ao salvar.

Antes de uma nova build, o autor pode importar suas calibrações com `python Source/tools/export_wheel_defaults.py --settings "CAMINHO/settings/hotw/hands.json"` (dependência: `Source/tools/requirements-dev.txt`). A importação mantém os padrões já existentes e atualiza os volantes presentes nesse arquivo. A build usa os padrões versionados em `Source/mod/hotw/handsDefaults.json`.

O rodapé do menu mostra a logo do Buy Me a Coffee ao lado do convite de apoio, do link de 1matzh e do botão Copy link. O botão copia o endereço para o jogador colar em seu navegador.

Instalação: `powershell -ExecutionPolicy Bypass -File Source/tools/Install.ps1`

Limpeza dos arquivos gerados: `powershell -ExecutionPolicy Bypass -File Source/tools/Clean.ps1 -Apply`. Sem `-Apply`, o comando apenas mostra a quantidade e o tamanho dos arquivos. Para incluir capturas de teste e caches deste mod no jogo, informe `-UserFolder` com a pasta ativa que contém `mods` e `settings`, com o jogo fechado. Relatórios, modelos editáveis, texturas e perfis do jogador são preservados. O instalador mantém no máximo três backups e não cria outro ao reinstalar um ZIP idêntico.

O instalador usa a pasta de usuário indicada pelo launcher e copia somente `handsonthewheel.zip`. Não altera arquivos originais do jogo. Feche o jogo antes de atualizar.

## Direção inicial

O mod identifica o prop de direção e aplica o perfil da malha do volante, compartilhado entre carros. Volantes sem perfil precisam de calibração. Os testes de pose cobrem o D-Series e o Bolide; suporte irrestrito a veículos de terceiros ainda depende das convenções dos respectivos props.

Colunas, eixos, paddles, botões e emblemas que também usam o sinal `steering` não bloqueiam mais a configuração. A ancoragem dos braços copia a origem que o jogo calculou para a malha do volante, incluindo os casos sem posição explícita no JBeam. Em **Debug**, o menu informa se o volante equipado usa uma configuração do jogador, um padrão incluído no mod ou não tem configuração; um volante compartilhado reaproveita o mesmo perfil em outros veículos. A lista de referência contém os volantes oficiais do jogo instalado, sem acrescentar uma aba ao menu.

O rig atual usa a animação importada como base. O IK posiciona os braços e mantém o ponto de pegada no aro, preservando a rotação original dos punhos da animação. Com Elbow width em zero, os cotovelos usam a pose base; as passagens de soltura e troca de pegada continuam derivadas do clip. Veja [correções e validação de pose](Source/docs/CORRECOES-IK-2026-09-29.md) e [retomada da pegada em 270°](Source/docs/RETOMADA-PEGADA-2026-09-30.md).


Na 0.3.0, os pés seguem diretamente os props animados de acelerador, freio e embreagem, sem procurar/importar geometrias dos veículos. Os padrões incluídos e as calibrações manuais continuam tendo prioridade. Um pedal sem padrão começa na origem do próprio prop; o jogador ajusta posição/rotação em Feet e grava somente ao clicar em Save. Carregamento, condução e preview não salvam contatos automaticamente. Os ajustes permanecem no arquivo habitual `settings/hotw/feet.json`.

O painel usa [ícones SVG próprios](Source/docs/ICONES-DA-INTERFACE.md), inclusive nas setas dos seletores.


Na aba **Character**, basta escolher uma cor para **Clothing & accessories** ou **Skin & hair**, ajustar o brilho se quiser e clicar em **Apply color**. A cor também funciona em áreas cinzas, sem opções de efeito. As escolhas são salvas por personagem e **Original** restaura cada grupo separadamente. [Funcionamento e preparação de novos materiais](Source/docs/CORES-DE-PERSONAGENS.md).


Os ajustes de **Body** ficam em `settings/hotw/body.json`, por modelo de veículo; trocar o volante mantém a posição do corpo. **Hands** fica em `hands.json`, por volante, e **Feet** em `feet.json`, por pedal. Cada editor salva apenas o seu grupo. Ao trocar de aba, o preview não salvo é descartado. Os padrões de corpo do mod ficam em `hotw/bodyDefaults.json`; podem ser importados com `export_body_defaults.py --settings CAMINHO/body.json`.

Na primeira leitura, `wheels.json` é separado em Hands/Body e `pedals.json` passa para Feet. A migração verifica os novos arquivos e guarda os originais em `settings/hotw/migration-backup/` antes de retirar os nomes antigos. Arquivos novos já existentes têm prioridade. Se um Body antigo pertencer a um volante compartilhado ou desconhecido, a associação ao modelo é concluída quando o veículo real é conhecido, preservando os valores antigos.

A câmera **Enhanced Interior Camera** (`enhanceddriver`) usa as mesmas regras de cabeça, pescoço e fechamento do tronco da câmera interna normal. Mãos, braços e corpo continuam visíveis conforme as preferências do jogador.

A cabeça acompanha a direção de visão em primeira pessoa; nas outras câmeras, vira para olhar para a posição da câmera. Ambos os movimentos são suaves, divididos entre pescoço e cabeça. Os limites de animação são 45° para cada lado, 45° para baixo e 35° para cima; a inclinação lateral da câmera não torce o pescoço. Os movimentos não alteram a calibração do corpo nem os contatos das mãos e dos pés.

Quando a câmera externa está atrás do piloto, a cabeça descansa nivelada e não tenta alternar entre os limites laterais. Ao aproximar a câmera das laterais, o acompanhamento entra gradualmente. A inclinação original do osso é compensada para que olhar para um alvo nivelado não levante a cabeça além do necessário.
