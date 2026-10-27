# Proteção de motion blur

## Ajustes da 0.4.1 beta

A captura limpa usa `GFXFormatR16G16B16A16F`, preservando valores de cor HDR
em vez de limitar o buffer a um formato normalizado de 8 bits. A composição
restaura somente RGB e mantém o alpha do passe nativo. A variante de shader
usa `HOTW_MASK_REVISION=5` para não reutilizar a compilação anterior.
Os controles **Enable mod** e **Motion blur mask**, em Settings > General,
desligam os efeitos privados sem modificar os ajustes gráficos do jogador.
A validação local cobre criação do buffer, ciclo de ativação/desativação,
compilação e saída SDR. Em 26/10/2026, o autor confirmou no jogo que a saída
HDR ativa resolveu o aspecto cinza da máscara. O diagnóstico local também
registrou suporte HDR e saída scRGB em Direct3D 12 e Vulkan no monitor usado.

Integração autorizada do `PMDepthMask_V025_HOTW_GROUND_CUTOFF.zip`, em 21/10/2026.
O código original foi fornecido na instalação local pelo autor do HOTW após obter
permissão do desenvolvedor. A atribuição acompanha o ZIP em
`hotw/third-party-notices.txt` e nos arquivos adaptados.

A V028 `HOTW_DepthMask_V028_INDEPENDENT_FRUSTUM.zip` foi comparada com esta
integração. Ela usa a extensão `hotwDepthMask`, objetos `HOTWDepthMask020*`,
buffers `#HOTWDepthMask020*` e shaders em `postFx/hotwDepthMask/`. O HOTW já
usava `HOTWMotionBlur*`, `#HOTWCleanBuffer`/`#HOTWMaskBuffer` e `postFx/hotw/`,
sem sobreposição desses recursos com a V025 ou a V028. Os passes dos dois
pacotes capturam antes do blur nativo e restauram depois; nenhum substitui o
shader nativo ou modifica as opções gráficas do outro. Essa comparação não
exige importar o framework genérico de grupos nem a GUI da V028.

Foi incorporado o teste conservador de frustum da V028: os três passes dormem
se os bounds estão totalmente fora da câmera ou além de 168 m. A margem inclui
feather, expansão e cauda de movimento; interseções parciais com o plano próximo
continuam protegidas. Não é necessário instalar uma segunda máscara para HOTW.

O HOTW captura o backbuffer antes do efeito nativo, produz uma máscara de
profundidade e restaura a imagem limpa depois do motion blur. Mantém a expansão
na direção do movimento, suavização de bordas e exclusão do chão do V025.
O efeito continua aplicado normalmente ao restante da imagem. Nenhuma opção
gráfica do jogador é alterada. O aviso antigo foi retirado.

A máscara considera somente `hotwRigActor` e `hotwFullBodyDriver`, usando os
bounds nativos dos personagens unidos aos ossos da pose atual dos braços e
dedos, com uma margem de 5,5 cm. O volume inclui também a posição do frame
anterior, sem acumular frames antigos; teleporte/recriação descarta esse rastro.
Isso cobre a mão que sai do volante para a alavanca. Não percorre a cena, não procura veículos de
outros mods e não importa GUI nem dependências EnvTraffic. Os três passes só
ficam habilitados enquanto há personagem visível e motion blur nativo ativo,
ou enquanto a visualização da máscara estiver habilitada no Debug.
Os recursos são reutilizados e removidos ao sair do mapa/descarregar a extensão.
Consultas da superfície são limitadas a quatro amostras por atualização,
reutilizadas por 0,125 s ou até o personagem se deslocar 0,75 m.

Trata-se da máscara aproximada de profundidade do V025, não de vetores de
velocidade reais da malha nem de um buffer exato de identificação do personagem.
Objetos com profundidade sobreposta dentro dos bounds podem compartilhar a
restauração. Mudanças na ordem do postprocessamento são acompanhadas sem alterar
o efeito nativo. VR, múltiplas views e outros renderizadores exigem validação
específica. A integração nativa de teste isola o ZIP original e o restaura depois.

# Rotação da pegada

As novas edições usam `gripRotation = [pitch, twist, yaw]`, em graus, sem converter
os valores de volta de matrizes para Euler. Isso evita o salto em ±90°. A ordem
é yaw → pitch → twist no referencial da pegada. A posição continua no referencial
da cabine e independe de Body. A antiga `rotation` mantém pitch/yaw como base;
seu componente Y, usado pelo antigo slider Twist, passa a ser interpretado como
torção anatômica. A interface expõe esse valor em `gripRotation` sem alterar a
posição salva. Leitura e Cancel não regravam arquivos; a conversão de formato
só é persistida ao salvar explicitamente. Salvar continua separado por alavanca e mão.
Reset remove tanto a base antiga como os novos ajustes.

O antebraço acompanha a torção axial, mantendo a direção cotovelo–punho. O osso
`ForeArm_END`, situado no meio do antebraço, usa a referência de bind da malha,
sem herdar a flexão do punho presente na pose de volante. Sua posição acompanha
o comprimento resolvido do antebraço. A torção é compartilhada com o braço para
reduzir a deformação na costura do cotovelo. Os quatro dedos recebem fechamento
adicional sobre a animação original, nos eixos das articulações, preservando
os comprimentos e o polegar. O fechamento acompanha o peso da pegada e evita
enrolar a ponta dentro da região central do pomo. O contato da palma é preservado.

# Cobertura e diagnóstico

A suavização só estende a borda: pixels centrais da máscara mantêm cobertura
100%, evitando misturar novamente o blur em dedos finos. A expansão de 17,94 px
e o feather de 48 px continuam no compositor existente, sem passes adicionais.
Os shaders usam uma revisão explícita para separar o cache de builds anteriores.

Em Debug → Debug overlay → Motion blur mask, a cobertura efetiva do compositor
é destacada em verde, incluindo suas bordas e o corte do chão. O checkbox depende
de Enable debug; desligar o Debug remove a sobreposição sem mudar as opções
gráficas. Current values consulta posições/rotações de Body, mãos do volante,
pegada da alavanca e pés, personagem/cores, opções e estado da máscara. A consulta
é feita apenas enquanto esse painel está montado; não há relatórios em disco.

# Tempo da troca

O observador lê `isShifting` do câmbio manual antes da mudança de `gearIndex`,
e `targetGearIndex` do sequencial quando disponível. Não substitui callbacks de
input ou funções do câmbio. Cada operação recebe um identificador com mensagens
de início, continuação e fim; completar a marcha ou atravessar o neutro não
reproduz um segundo gesto. O movimento público da alavanca mantém a pegada ativa.
Nas transmissões que não expõem antecipação, a aproximação começa na mudança
observável; não é possível preceder um sinal que o veículo ainda não informou.

A mão aproxima em 0,09 s com interpolação suave, segura o contato durante a
operação e retorna em 0,20 s. Trocas próximas continuam a partir do peso atual;
não se acumula uma fila de visitas à alavanca. Paddles continuam usando os clipes
originais e as trocas internas em D/S não produzem gestos de alavanca.

# Validação

`Source/experiments/hand-anchor-0.4.0-motion-mask-final-20261021-231440/result.json`:
teste no BeamNG 0.40 aprovado sem o ZIP original carregado. Comparação de
capturas do Scintilla a aproximadamente 106 km/h, intensidade de blur 1,5:
mãos borradas sem proteção, detalhes da luva recuperados com proteção e cenário
ainda com blur. A referência com blur desligado e as saídas dos shaders foram
conferidas visualmente; não houve saída de fallback no teste final.

No ETK sequencial, poses de twist ±120° mantiveram o contato da palma, com erro
inferior a 0,0001 m. A interface real passou pelas duas direções em ±90° e até
±178° (passos de 2° do slider), salvamento, cancelamento, navegação e Debug.
Nove regressões locais aprovadas incluem 362 poses de twist entre ±180° nas
duas mãos, controles Vue reais, persistência dos dois referenciais, independência
de Body e ciclo de vida da máscara. Os arquivos e settings do jogador foram
restaurados pelo harness antes da instalação do ZIP final.

Atualização de 22/10/2026:
`Source/experiments/hand-anchor-0.4.0-v028-wrist-final-20261021-235952/result.json`
aprovado no jogo, com os shaders integrados e a calibração real de
`pickup_shifter_T` (Twist antigo 88°). A captura da calibração, de ±120° e o teste
de UI preservaram o contato da palma; leitura/Cancel conservaram o arquivo do
jogador. As comparações de máscara em movimento também passaram. A comparação
visual de punho usa o solver anterior com o mesmo contato/referencial atual,
isolando a alteração do solver; não é uma reprodução de todas as conversões
de eixos existentes nas builds antigas.

Onze regressões locais aprovadas incluem o skinning de 980 amostras reais da
luva (duas mãos, sete poses), sem perda de escala na região do punho, além das
362 poses completas de giro e verificações de contatos, continuidade, Body,
cancelamento e persistência. O teste de máscara mantém recursos fictícios dos
dois namespaces externos e confirma que eles não são alterados. O teste de
frustum cobre objetos atrás da câmera, fora da tela e intersectando o plano
próximo. A comparação com a V028 foi de código/recursos; o teste nativo isolou
o ZIP V025 original, sem carregar uma segunda máscara independente.

Atualização de cobertura/pegada em 22/10/2026:
`Source/experiments/hand-anchor-0.4.0-live-mask-grip-final-20261022-015207/result.json`
aprovado no BeamNG 0.40. O ETK sequencial executou uma única ida e um retorno,
com contato em 0,116 s desde o comando de troca e erro de palma abaixo de 0,0001 m.
As capturas da troca em movimento, dedos fechados, máscara e referência sem blur
foram inspecionadas. A calibração 88° do pickup e a UI real também passaram:
salvar/cancelar por mão, slider completo, navegação, sete grupos de valores e
toggle da máscara. `image-check.json` confirma saída válida e destaque verde.

O teste focado `hand-anchor-0.4.0-mask-overlay-revision2-20261022-014914` confirmou
visualmente a sobreposição tanto com blur ligado como desligado. A primeira
tentativa identificou reutilização do shader antigo pelo cache do jogo, corrigida
pela revisão de compilação explícita, sem apagar o cache de outros recursos.
As regressões locais adicionais cobrem antecipação manual/sequencial, tokens,
continuação/fim, ausência de replay, transição seletor→paddle, comprimento dos
dedos, união dos bounds atuais/anteriores e consulta Debug apenas sob demanda.
