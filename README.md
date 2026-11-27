# Hands on the Wheel

Mod para BeamNG.drive com motorista completo, animações de volante, pedais e troca de marcha, catálogo de personagens com materiais PBR e ajustes no menu **Pausa → Mods → HOTW Settings**.

**Versão 1.0.0.** O pacote padrão fica em `Dist/hotw-1.0.0.zip`.

## Configuração no jogo

- **Body:** posição, rotação e tamanho do corpo, além da postura dos braços.
- **Hands:** posição e rotação de cada mão no volante ou na alavanca, com tamanho independente do corpo.
- **Feet:** posição, rotação e tamanho dos pés, nos pedais ou em repouso.
- **Character:** seleção dos personagens, passageiros por banco, visibilidade, animações e cores. A seleção dos passageiros é global e acompanha apenas o veículo atual; eles saem do carro anterior ao trocar de veículo. O ícone circular de passageiro ao lado de uma opção define se ela também pode ser ativada nos passageiros; o toggle principal desligado desativa a função para ambos e bloqueia o botão de passageiro, preservando sua seleção. Os passageiros mantêm a pose base das pernas, sem seguir os pedais. Bancos de veículos sem suporte ao Bob também podem ser detectados pelas malhas e pelos nós físicos dos assentos. A altura dos passageiros traseiros possui um ajuste global de −30 a +30 cm. A máscara de motion blur também protege os passageiros visíveis.
- **Settings:** ativação do mod, máscara de motion blur, limite de alongamento e ferramentas de debug.

Ative **Editing mode** para usar a grade e seus controles de posição/rotação. As demais opções podem ser usadas sem iniciar a edição. Os sliders com **Apply** precisam ser aplicados antes de salvar. **Save** grava; **Cancel** descarta o preview. Em Hands, salvar preserva os ajustes pendentes do volante e da alavanca.

Reset, Cancel e Save ficam em um rodapé fixo durante a edição. Salve ou cancele antes de trocar de aba ou fechar o menu; a interface avisa e mantém os ajustes pendentes. As abas principais usam apenas texto e os controles se reorganizam conforme a largura do painel.

Com o menu visível, **Q** volta uma aba e **E** avança. Os indicadores de tecla nas extremidades da barra são apenas visuais. Com o foco nos botões das abas, use também as setas esquerda/direita, **Home** e **End**. Os atalhos não interferem na digitação em campos de texto. Operações de edição em andamento mantêm a navegação bloqueada até terminar.

O corpo acompanha a cabine; mãos e pés acompanham as referências animadas do veículo. A troca de marcha suporta alavancas e paddles, incluindo seletores automáticos P/R/N/D e eventos em novas gravações de replay. A cabeça pode permanecer reta e acompanhar a câmera lateralmente; acompanhar a câmera vem desligado por padrão. As animações de volante, pedais e marcha têm controles independentes.

Nos carros manuais com pedal de embreagem e alavanca, pressionar a embreagem antecipa a mão até o câmbio. Ela espera enquanto o pedal estiver pressionado e volta ao volante ao soltá-lo, mesmo sem trocar de marcha. A embreagem automática não inicia essa antecipação.

A máscara de motion blur protege o motorista sem alterar as opções gráficas do jogador. Desative **Enable mod** para restaurar os ocupantes oficiais do jogo. O veículo atual pode recarregar ao mudar essa opção. A câmera Enhanced Interior Camera usa as mesmas regras de visibilidade da câmera interna normal.

## Catálogo de personagens

O ZIP padrão inclui somente o **HOTW Driver** e funciona de forma independente, sem cliente de catálogo, servidor local ou código de download de personagens. O **HOTW Hub** é um addon opcional separado. Todos os personagens compatíveis usam o esqueleto compartilhado `hotw-humanoid-v4`, com 74 ossos, incluindo suportes de rotação dos antebraços, extensão das panturrilhas e olhos. Motorista e passageiros usam a mesma estrutura; as calibrações pessoais continuam independentes do personagem.

Sem o addon, o cartão de personagens explica como instalá-lo. Instale `hotw-hub-addon-1.0.0.zip` ao lado do ZIP padrão na pasta `mods` e reinicie o jogo para habilitar **Character → Download more characters**. O addon gerencia os personagens em `hotw/characters/`; pastas locais existentes continuam funcionando sem conexão. Novos personagens precisam estar convertidos para o esqueleto compartilhado. As animações anteriores foram preservadas em `Source/animations/`; os canais de movimento do pacote usam identificadores `motion.*`, separados dos ossos de deformação.

## Configurações e compatibilidade

As configurações pessoais ficam em `settings/hotw/` na pasta de usuário do jogo:

- `body.json`: corpo por modelo de veículo.
- `hands.json`: mãos por volante; pegadas de alavanca por malha e mão esquerda/direita.
- `feet.json`: pés por pedal ou posição de repouso.
- `character.json` e `interface.json`: personagem, cores e preferências.

Os padrões incluídos ficam em `Source/mod/hotw/bodyDefaults.json`, `handsDefaults.json` e `feetDefaults.json`. Ajustes pessoais têm prioridade. A migração de `wheels.json` e `pedals.json` de versões antigas continua disponível e mantém backups dos dados originais.

O catálogo inclui oito modelos de taikoro3 e o Takumi de Zenkay e Neitancrost. Os créditos de cada personagem aparecem no catálogo e na interface de seleção.

## Desenvolvimento

- `Source/mod/`: código e recursos do mod.
- `Source/assets/`: fontes editáveis, incluindo o Blender atual do HOTW Driver com as texturas incorporadas. O projeto do Substance Painter e os rascunhos ficam no ambiente local.
- `Source/tools/`: exportação, build, instalação e limpeza.
- `Source/tests/`: testes locais e roteiros de validação no jogo.
- `Source/docs/`: documentação técnica e histórico das correções.
- `Source/experiments/`: insumos de testes e de autoria, além de saídas de validação locais. Relatórios históricos de execução podem ser consultados no histórico do Git.
- `Dist/`: pacotes e demais saídas geradas localmente.
- `Media/`: ZIP final das imagens e textos preparados para o vídeo.

```powershell
# Preparar o pacote após modificar materiais ou texturas
python Source/tools/prepare_runtime_package.py

# Gerar Dist/hotw-1.0.0.zip independente, somente com o HOTW Driver
& Source/tools/Build.ps1

# Gerar o addon opcional, que fornece o catálogo e os downloads de personagens
& Source/tools/Build-HubAddon.ps1

# Gerar um pacote com todos os personagens para testes de desenvolvimento
& Source/tools/Build.ps1 -ArchiveName hotw-1.0.0-bundled-test.zip -BundleCharacters

# Instalar com o jogo fechado; mantém uma única cópia do HOTW
& Source/tools/Install.ps1 -UserFolder 'CAMINHO/BeamNG.drive/current'

# Conferir e remover temporários gerados
& Source/tools/Clean.ps1
& Source/tools/Clean.ps1 -Apply
```

A limpeza preserva fontes, calibrações, relatórios JSON, mídia final e backups identificados como `*-release.zip`. Para limpar também os caches privados do mod no jogo, use `Clean.ps1 -UserFolder CAMINHO -Apply`, com o jogo fechado. As configurações pessoais não são apagadas.

Para acrescentar padrões do autor, use `export_body_defaults.py`, `export_wheel_defaults.py` e `export_pedal_calibrations.py` com os respectivos arquivos de configuração. Depois gere novamente o ZIP. Não edite o pacote diretamente.

## Documentação

- [Antecipação pela embreagem — 0.4.1](Source/docs/EMBREAGEM-0.4.1.md)
- [Atalhos das abas](Source/docs/ATALHOS-ABAS.md)
- [Animações, postura e salvamento](Source/docs/ANIMACAO-E-AJUSTES-0.4.0.md)
- [Materiais PBR](Source/docs/MATERIAIS-PBR.md)
- [Troca de marcha](Source/docs/TROCA-DE-MARCHA-0.4.0.md)
- [Alvos das alavancas](Source/docs/SHIFT-TARGETS.md)
- [Pés e pedais](Source/docs/PES-E-PEDAIS.md)
- [Tamanho e pés sem pedais](Source/docs/TAMANHO-E-PES-SEM-PEDAIS.md)
- [Cores dos personagens](Source/docs/CORES-DE-PERSONAGENS.md)
- [Motion blur](Source/docs/MOTION-BLUR-MASK.md)
- [Temporários e cache](Source/docs/TEMPORARIOS-E-CACHE.md)

Relatórios de suporte podem ser gravados explicitamente pelo console Lua GE com `extensions.hotw.writeRenderDiagnostics()`. O mod não grava esses relatórios periodicamente durante o jogo.

## Pedidos de remoção de personagens

Se você é proprietário de um personagem do catálogo e deseja sua remoção, entre em contato com [1Matzh no fórum do BeamNG.drive](https://www.beamng.com/members/1matzh.835029/).
