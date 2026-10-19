# Padrão de personagens e visibilidade do motorista

Referência estabelecida na beta 0.2.0, em 12/10/2026. Este documento registra o comportamento atual e os critérios para preparar futuros personagens. A versão 0.3.0 inclui a aba Character, com o piloto original e seis modelos de taikoro3 cujo uso foi autorizado, conforme informado por 1Matzh.

## Catálogo e troca de personagem

`hotw/characters.json` contém os nomes de `assets/ac_characters/info.txt`, autoria, miniatura e caminhos do modelo, materiais e contatos dos pés. A aba Character apresenta os cartões com imagem, nome e o autor individual vindo do catálogo. As imagens são renderizações locais dos modelos, preparadas antes da build; abrir a aba não cria um personagem de prévia no jogo.

A seleção é global e fica em `settings/hotw/character.json`. Não sobrescreve `wheels.json`, `pedals.json` ou `interface.json`. A troca substitui o único ator existente e mantém o clip calibrado de direção. Cada personagem tem suas próprias medidas de contato da sola. Uma escolha removida do catálogo volta ao piloto original; uma falha de importação restaura o personagem anterior e informa o erro pelas notificações do mod. Selecionar novamente a mesma opção não recria o ator. Mudanças de câmera e reset também não recriam o personagem.

`Source/tools/export_characters.py` prepara os seis KN5 locais. As poses de bind diferem apesar dos nomes dos ossos serem iguais: o exportador adapta a geometria e os pesos aos inverse binds canônicos, preservando os triângulos originais. Também aplica `leg_skin.py`, separa as partes por influência dos ossos, fecha os recortes necessários e mede novamente os contatos com `export_pedal_contacts.py`. Golas abertas podem formar cadeias de borda: o fechamento conecta somente as duas extremidades de cada cadeia, sem juntar camadas diferentes. Peças independentes já fechadas, como as do Dummy, não recebem tampa artificial.

Cada malha e material usa um nome exclusivo por personagem. Os 55 ossos permanecem compartilhados. As fontes COLLADA adicionais usam extensão `.xml` dentro de `hotw/characters/<id>/`, evitando a importação automática de todos os personagens pela busca de malhas de veículos. O renderer lê apenas o escolhido, prepara o `.dae` temporário e usa a limpeza existente de `temp/hotw/full-body`. Não renomear essas fontes para `.dae` no pacote. Depois de preparar/revisar os modelos, atualizar `Source/package-files.txt` e gerar a build normalmente.

As fontes adicionais já incluem a normalização dos binds e o único clock nativo, preparados por `native_character_shape.py`; catálogo e inventário registram `nativeReady: true`. Isso evita percorrer e reescrever o XML grande de cada personagem várias vezes durante a troca no jogo. A conversão usa a mesma definição do clock do renderer original. O medidor de contatos reconhece os binds normalizados e preserva as mesmas medidas físicas. Não marcar uma fonte não preparada como `nativeReady`.

`Source/tools/render_character_portraits.py` produz as miniaturas a partir dos modelos texturizados, sem IA e sem dependência de Blender. O comando sem argumentos regenera a miniatura do piloto original; o exportador de personagens regenera as demais. Para atualizar apenas um modelo: `python Source/tools/export_characters.py --only dummy_robot`. Sem `--only`, todos são regenerados. `Source/tests/test_characters.py` verifica catálogo, materiais, unicidade das malhas, pesos, inverse binds, preservação dos triângulos, contatos dos pés e persistência/rollback. O teste nativo usa `Run-FullBodyValidation.ps1 -CharactersOnly`, sem capturas, restaurando build e configurações ao terminar.

## Regras de apresentação

Pés também devem usar o contato medido na ponta da sola de cada personagem, incluindo pontas curvas. Depois de trocar botas/geometria/pesos, regenere `hotw/rigged/feet.json` com `Source/tools/export_pedal_contacts.py` e confira ambos os pés, pedais suspensos/de piso e rotações no editor. Rotacionar deve preservar o contato da ponta; o osso do tornozelo não é o contato. Prepare a ligação calça/bota com mistura gradual entre os ossos existentes da canela e do tornozelo, preservando a aparência neutra, como em `leg_skin.py`. O joelho permanece próximo da pose base, com subida até 2 cm e acompanhamento lateral discreto. Confira a roupa comprimida, estendida e torcida, sem um punho rígido ultrapassando a bota. Processo e critérios em [PES-E-PEDAIS.md](PES-E-PEDAIS.md).

O personagem deve continuar sendo um único modelo com esqueleto compartilhado. As divisões de malha servem para materiais e visibilidade; não devem criar outro objeto de braços, outro motorista ou física própria. Corpo e ombros acompanham a cabine; mãos acompanham o volante. Ocultar uma parte não remove seus ossos nem muda a animação, a calibração ou o contato das mãos.

Todos os personagens devem seguir esta mesma tabela. Uma parte só aparece quando a preferência correspondente do jogador está ligada.

| Parte | Identificação usada pelo renderer | Preferência | Câmera do motorista | Outras câmeras |
| --- | --- | --- | --- | --- |
| Luvas/mãos | `rig_hotw_gloves_…` | Hands | Visível | Visível |
| Mangas/braços | `rig_hotw_sleeves_…` | Arms | Visível | Visível |
| Torso/pernas e acessórios do corpo | `rig_hotw_body…` | Body | Visível | Visível |
| Cabeça, rosto, capacete e acessórios da cabeça | `rig_hotw_head_…` | Head | Oculto | Visível |
| Pescoço e transição da gola | `rig_hotw_neck…`, exceto o fechamento abaixo | Body | Oculto | Visível |
| HANS ou acessórios equivalentes ao redor do pescoço | `rig_hotw_collar_…` | Body | Oculto | Visível |
| Fechamento da abertura do pescoço | `rig_hotw_neck_cover…` | Body | Visível | Oculto |

Regras adicionais:

- Ao sair do veículo para caminhar, ocultar o personagem inteiro, independentemente da câmera e das preferências. Ao reentrar, reaplicar a tabela.
- Trocar de câmera deve alternar a visibilidade das partes existentes, sem recarregar o modelo, gerar DAE ou reiniciar a pose. Reset também reaproveita o personagem.
- O jogador pode ocultar Body, Head, Arms e Hands separadamente. Não ligar uma dessas opções automaticamente ao trocar de skin ou câmera. As preferências atuais ficam em `settings/hotw/interface.json`; calibrações por volante ficam separadas em `settings/hotw/wheels.json`.
- O debug possui controles próprios e usa o esqueleto da pose do renderer. A ocultação de uma malha não implica ocultar ou remover seus ossos do debug.

Atualmente, a câmera do motorista é identificada por `core_camera.getActiveCamName(0) == 'driver'`. A classificação depende da câmera ativa, não da direção para a qual o jogador olha: cabeça, pescoço e HANS permanecem ocultos ao olhar para baixo, para os lados ou para trás. Caso sejam adicionados outros modos de primeira pessoa, revisar essa classificação explicitamente, mantendo as mesmas regras entre personagens.

## Preparação da geometria

### Personagem que troca somente materiais ou texturas

Reutilizar a geometria, o esqueleto, as partições e o fechamento já preparados. Manter os nomes reconhecidos pelo renderer e o mapeamento dos materiais. Conferir a textura e a aparência do fechamento junto do novo macacão; ele deve combinar com o tecido ao redor da abertura.

### Personagem que troca o modelo

1. Preparar o modelo para o rig compatível com o mod, verificando coordenadas, escala, hierarquia, pesos e inverse binds. A animação e o personagem usam os mesmos 55 ossos originais. Um modelo com outro rig precisa de adaptação antes de usar a animação existente.
2. Particionar mãos, mangas, corpo, cabeça, pescoço e acessórios conforme seus papéis na tabela. Preservar todos os triângulos originais, especialmente na ligação entre braços e tronco. Não cortar definitivamente o pescoço: ele deve reaparecer nas câmeras externas.
3. Inspecionar o resultado com cabeça, pescoço e acessórios próximos da câmera ocultos. Golas altas, cachecóis e outros elementos que possam ocupar a visão precisam de uma partição apropriada; não devem permanecer misturados ao torso visível em primeira pessoa.
4. Se a ocultação abrir o torso, gerar um fechamento rente à borda, sem reconstruir um pescoço alto que volte a obstruir a visão. Integrar esse fechamento ao mesmo modelo e esqueleto, com visibilidade exclusiva da câmera do motorista. Se o torso já estiver fechado, não é necessário criar uma tampa adicional.
5. Aplicar ao fechamento o material da roupa, UVs adequadas e normais coerentes com os eixos do modelo. Manter as posições e os pesos dos vértices da borda iguais aos do torso, para evitar frestas durante a deformação. Conferir o tecido, as costuras e a iluminação, além de verificar se a abertura está fechada.
6. Atualizar o inventário de malhas e os materiais do asset. Se forem adicionados arquivos de runtime, atualizar também `Source/package-files.txt` antes da build.

O exportador atual, [export_full_body.py](../tools/export_full_body.py), é específico para o driver local usado na beta. Ele identifica a região do pescoço pelos ossos `DRIVER:RIG_Head` e `DRIVER:RIG_Nek`, incluindo faces de transição quando algum vértice tem pelo menos 0,5 de influência combinada. Esses nomes e esse limiar são detalhes deste asset: conferir e adaptar o corte ao preparar outro modelo.

[neck_cover.py](../tools/neck_cover.py) encontra as arestas compartilhadas entre corpo e pescoço, reúne contornos fechados e gera o fechamento com os vértices da borda e um centro por contorno. A implementação atual admite no máximo quatro influências por vértice e assume o eixo vertical do asset atual para a normal central. Verificar esses pressupostos antes de reutilizá-la com outro rig. No personagem atual são 14 segmentos e 14 triângulos; essa quantidade não é um requisito para futuros personagens. Contornos não fechados ou não manifold precisam ser corrigidos na preparação da malha.

## Integração no renderer

A regra está em [fullBodyRenderer.lua](../mod/lua/common/hotw/fullBodyRenderer.lua), na função `visibility`. O inventário atual está em [fullbody.json](../mod/hotw/rigged/fullbody.json).

O teste de `rig_hotw_neck_cover…` deve permanecer **antes** do teste genérico de `rig_hotw_neck…`, pois os nomes se sobrepõem. Inverter a ordem ocultaria o fechamento em primeira pessoa e reabriria o buraco.

Malhas sem classificação reconhecida atualmente recebem a preferência Body. Não depender desse fallback para cabeça, pescoço ou acessórios próximos da câmera: usar nomes reconhecidos ou acrescentar uma classificação explícita. O padrão deve depender do papel da parte, e não do personagem escolhida.

## Validação de uma novo personagem

Na preparação atual, os pesos Foot da bota são incorporados a Hill preservando a aparência neutra. O nó Foot existente passa a controlar a extensão da canela com o mesmo delta de rotação de Shin, sem a torção do pé. A região longa recebe pesos lineares para uma deformação axial; só a faixa final do punho mistura a orientação de Hill. `fullbody.json` registra `calfSkin.footNodeRole = calf_extension`, permitindo que o medidor de sola considere apenas Hill como influência física da bota. Não adicionar esse nó de controle à medição da sola nem apresentá-lo como ponta física no debug. Adaptar esse papel se uma futuro personagem precisar de articulação independente dos dedos dos pés.

Regenerar também os contatos em `hotw/rigged/feet.json`: ponta, direção da sola, normal e calcanhar. O comprimento da bota orienta o apoio acelerador/freio; não reutilizar medidas de outro personagem. A lateral do joelho varia até 3 cm da pose base, profundidade até 2,5 cm e subida entre zero e 2 cm. Adaptar a mistura de pesos de `leg_skin.py` à geometria da nova calça, mantendo até quatro influências e a aparência neutra. Essas são escolhas visuais do personagem atual, não limites anatômicos universais.

Antes de integrar umo personagem, conferir:

- Primeira pessoa olhando totalmente para baixo, para ambos os lados e para trás: sem cabeça, pescoço, gola ou acessórios obstruindo a visão; torso fechado e aparência da roupa consistente.
- Câmeras externas: cabeça/pescoço/acessórios completos quando suas preferências estão ligadas; fechamento interno oculto, sem sobreposição ou faces extras visíveis.
- Cada opção de visibilidade isoladamente, todas desligadas e sair/reentrar no veículo. O fechamento acompanha Body; as preferências não são alteradas pela troca de câmera.
- Direção, largura dos cotovelos, edição da posição do corpo e deslocamento do volante após colisão: mãos em contato, mangas contínuas e borda do fechamento sem frestas.
- Reset e alternância repetida de câmera: sem recriação do modelo ou importação COLLADA por troca.

Referências de verificação:

- [test_neck_cover.py](../tests/test_neck_cover.py): posições e pesos da borda, fechamento topológico e geometria finita. Adaptar as expectativas de quantidade para cada novo asset, preservando essas invariantes.
- [test_full_body_export.py](../tests/test_full_body_export.py): compatibilidade dos inverse binds.
- [test_leg_skin.py](../tests/test_leg_skin.py): aparência neutra preservada, punhos da calça acompanhando as botas em compressão/extensão/torção, contatos da sola regenerados sem alteração.
- [test_full_body_rig.py](../tests/test_full_body_rig.py): corpo/ombros fixos, mãos preservadas, deformação e largura dos cotovelos.
- [Run-FullBodyValidation.ps1](../tests/Run-FullBodyValidation.ps1) com `-InteriorOnly`: captura da visão olhando para baixo e da aparência externa no jogo, restaurando pacote e configurações ao finalizar. O teste padrão também cobre ciclo de vida, colisão e editor.

As capturas precisam ser inspecionadas visualmente. `screenshot.doScreenshot` é assíncrono: manter a câmera e sua visibilidade até a imagem ser renderizada, antes de mudar para outra câmera. Um relatório de sucesso dos transforms não confirma, sozinho, ausência de obstrução ou qualidade do fechamento.


## Personalização de cor

A 0.3.0 permite ajustar roupa/acessórios e pele/cabelo em canais separados. A classificação é explícita por material e deve acompanhar a preparação de novos personagens. Ver [CORES-DE-PERSONAGENS.md](CORES-DE-PERSONAGENS.md) para controles, persistência, atlas compartilhados, transformação HSL e limpeza dos temporários.

## Cabeça acompanhando a câmera

`headLook.lua` usa a direção final da câmera em primeira pessoa (`driver`/`enhanceddriver`). Nas outras câmeras, o alvo é a posição da câmera em relação à cabeça neutra. Ambos são transformados para os eixos do corpo editado (X esquerda, Y para trás, Z cima). Aplica yaw e pitch, ignorando roll. Os limites conservadores da animação são ±75° de yaw e pitch de 35° para cima a 45° para baixo; não representam uma medição anatômica universal. O movimento amortecido é independente da taxa de quadros. A troca de veículo limpa o estado.

Os ossos existentes `RIG_Nek` e `RIG_Head` dividem a rotação: o pescoço recebe 35% e a cabeça completa o restante. A base do pescoço permanece no tronco e a distância até a cabeça é preservada. Não há ossos novos, alterações nas poses salvas, reconstrução de malha ou gravação em disco por frame. As regras de visibilidade interna permanecem iguais. `test_head_look.py` verifica limites, sinais, suavização e independência dos outros ossos.

O alvo de olhar é absoluto no espaço do corpo: a orientação neutra de `RIG_Head` é decomposta uma vez, removendo sua inclinação para cima antes de aplicar o olhar solicitado. Isso preserva o roll original sem somar o pitch do bind à câmera. Os testes medem a direção efetiva do osso, incluindo seu bind, em vez de medir somente a rotação acrescentada.

Para câmeras externas, azimutes de 120° a 180° em relação à frente do piloto permanecem em repouso. Entre 120° e 90°, uma curva smoothstep introduz gradualmente yaw e pitch; na lateral e à frente, o acompanhamento é completo, dentro dos limites. Isso corresponde a uma zona de repouso de 60° para cada lado da traseira. Câmeras diretamente acima/abaixo da cabeça também mantêm o repouso. Primeira pessoa mantém o acompanhamento da visão sem essa zona.
