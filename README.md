# Hands on the Wheel

Mod experimental para adicionar braços e mãos acompanhando o volante em qualquer câmera do BeamNG.drive. A visibilidade pode ser ajustada pelas opções Hands e Arms do menu.

Ao sair do veículo para caminhar, o motorista fica oculto até entrar novamente. A edição usa a câmera escolhida pelo jogador, sem reposicioná-la automaticamente. Os ajustes seguem o referencial frontal do volante, com controles separados de profundidade e twist. A animação de direção repete o ciclo a cada 360° e não impõe um limite de voltas; o ângulo disponível depende do veículo e da configuração de direção do jogo.

**Estado:** 0.1.0 beta — animação esquelética nativa de direção, IK e ajustes por volante em **Pausa → Mods → Hands on the Wheel**. Abas Body, Hands e Debug, com prévia contínua e perfis salvos pelo jogador. O referencial dos braços usa o eixo do volante e a orientação da cabine, independentemente dos eixos da malha. Sem envio de polígonos por frame.

Comece em **Body** para posicionar o motorista e depois ajuste cada mão em **Hands**. Ative **Editing mode**, junto da grade: os controles de calibração ficam desativados até a edição começar. Carregamento, aplicação, salvamento e erros aparecem nas notificações do jogo, sem mensagens de processamento no menu. O slider **Elbow bend** ajusta o afastamento dos ombros em relação ao volante; valores negativos afastam os ombros e valores maiores os aproximam do volante, respeitando o alcance dos braços. Arrastar esse slider não refaz a animação: clique em **Apply** para ver o resultado e depois em **Save** para gravar. **Cancel** descarta as alterações. Visibilidade e debug podem ser usados sem ativar a edição.

O motion blur ainda pode borrar mãos e braços durante o movimento. Quando ele está ativo com intensidade maior que zero, o mod mostra uma notificação com o título **Hands on the Wheel: Warnings** no jogo, sugerindo desativá-lo ou reduzir sua intensidade em **Options → Graphics**. O mod não altera as opções gráficas automaticamente nem repete a notificação a cada troca de carro ou mapa.

Os assets são locais do Assetto Corsa; autorização de redistribuição não verificada. O protótipo animado anterior permanece em Source/experiments, fora do pacote instalado.

## Documentação

- [Como testar a versão atual](Source/docs/TESTE-0.1.0.md)
- [Proposta, viabilidade e arquitetura](Source/docs/PROJETO.md)
- [Plano de protótipo e critérios de aceitação](Source/docs/VALIDACAO.md)
- [Lista dos volantes oficiais para calibração](Source/docs/VOLANTES.md)

## Organização

- `Source/`: código editável, perfis, documentação e ferramentas de build/instalação.
- `Dist/`: somente o ZIP do mod, gerado a partir de `Source/mod/`. Não editar diretamente.

Build: `powershell -ExecutionPolicy Bypass -File Source/tools/Build.ps1`

O ZIP inclui as calibrações padrão em `hotw/wheelDefaults.json`. O jogador instala somente o ZIP: os ajustes feitos no menu continuam em `settings/hotw/wheels.json` e têm prioridade por volante. A atualização do ZIP acrescenta ou atualiza os padrões para os volantes sem ajustes pessoais, sem copiar esses padrões para o arquivo do jogador. Reset usa o padrão incluído no mod; a alteração só é gravada ao salvar.

Antes de uma nova build, o autor pode importar suas calibrações com `python Source/tools/export_wheel_defaults.py --settings "CAMINHO/settings/hotw/wheels.json"` (dependência: `Source/tools/requirements-dev.txt`). A importação mantém os padrões já existentes e atualiza os volantes presentes nesse arquivo. A build usa os padrões versionados em `Source/mod/hotw/wheelDefaults.json`.

O rodapé do menu mostra a logo do Buy Me a Coffee ao lado do convite de apoio, do link de 1matzh e do botão Copy link. O botão copia o endereço para o jogador colar em seu navegador.

Instalação: `powershell -ExecutionPolicy Bypass -File Source/tools/Install.ps1`

Limpeza dos arquivos gerados: `powershell -ExecutionPolicy Bypass -File Source/tools/Clean.ps1 -Apply`. Sem `-Apply`, o comando apenas mostra a quantidade e o tamanho dos arquivos. Para incluir capturas de teste e caches deste mod no jogo, informe `-UserFolder` com a pasta ativa que contém `mods` e `settings`, com o jogo fechado. Relatórios, modelos editáveis, texturas e perfis do jogador são preservados. O instalador mantém no máximo três backups e não cria outro ao reinstalar um ZIP idêntico.

O instalador usa a pasta de usuário indicada pelo launcher e copia somente `handsonthewheel.zip`. Não altera arquivos originais do jogo. Feche o jogo antes de atualizar.

## Direção inicial

O mod identifica o prop de direção e aplica o perfil da malha do volante, compartilhado entre carros. Volantes sem perfil precisam de calibração. Os testes de pose cobrem o D-Series e o Bolide; suporte irrestrito a veículos de terceiros ainda depende das convenções dos respectivos props.

Colunas, eixos, paddles, botões e emblemas que também usam o sinal `steering` não bloqueiam mais a configuração. A ancoragem dos braços copia a origem que o jogo calculou para a malha do volante, incluindo os casos sem posição explícita no JBeam. Em **Debug**, o menu informa se o volante equipado usa uma configuração do jogador, um padrão incluído no mod ou não tem configuração; um volante compartilhado reaproveita o mesmo perfil em outros veículos. A lista de referência contém os volantes oficiais do jogo instalado, sem acrescentar uma aba ao menu.

O rig atual usa a animação importada como base. O IK posiciona os braços e mantém o ponto de pegada no aro, preservando a rotação original dos punhos da animação. Os cotovelos seguem o plano da pose original; as passagens de soltura e troca de pegada continuam derivadas do clip. Veja [correções e validação de pose](Source/docs/CORRECOES-IK-2026-09-29.md) e [retomada da pegada em 270°](Source/docs/RETOMADA-PEGADA-2026-09-30.md).
