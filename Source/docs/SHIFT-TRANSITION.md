# Transição volante / alavanca — 0.4.1 beta

Fonte de animação: `Animation/HOTW_Shift_Transition/HOTW_Shift_Transition_Both_Hands.blend`.
As Actions RIGHT e LEFT são independentes. Os extremos são os frames 1 e 31;
os keyframes intermediários foram animados pelo autor do mod.

`tools/export_shift_transition.py`, executado pelo Blender em background,
avalia as constraints de IK e converte os ossos de volta aos eixos originais
do rig do jogo. Exporta 61 amostras por mão: trajetória do punho/cotovelo e
transformações locais das 15 falanges, incluindo o polegar. O arquivo fonte
não é salvo nem modificado. O JSON registra o SHA-256 do `.blend` usado.

O runtime carrega `hotw/rigged/shift-transition.json` uma vez. A fase avança
de 0 a 1 na aproximação, permanece em 1 no contato e volta de 1 a 0 no retorno.
O tempo de aproximação é 0,22 s e o retorno leva 0,28 s, para os movimentos
dos dedos ficarem visíveis. A duração da cena Blender é normalizada para
esses trechos, mantendo suas curvas de animação e a mesma fase em reverso.
Preparação pela embreagem, hold, eventos de replay e deduplicação continuam
usando a mesma máquina de estados. Uma nova troca durante o retorno parte
da fase atual, sem reiniciar a mão no volante.

`leverTransition.lua` preserva o afastamento autoral dos frames 1–7 no espaço
do volante atual, incluindo sua inclinação. Só depois começa a adaptar a
trajetória ao contato físico da alavanca, usando uma curva quíntica com
velocidade e aceleração zero nos limites. Assim o ajuste de posição/rotação
da alavanca não puxa a mão através do volante no início ou no final da volta.
O IK mantém os ombros e distribui o roll pela manga/luva.
As falanges usam os keyframes autorais; a curvatura procedural anterior não
é adicionada novamente. Em fase zero a pose é exatamente a do volante atual.
Paddles continuam usando seus próprios clips.

A transição também exporta a orientação do antebraço e a pose local de
`ForeArm_END`, que participa da deformação da base da luva/palma. O solve
usa a direção do cotovelo animado após uma entrada curta (12% da transição),
sem arrastar esse cotovelo para a pose antiga durante todo o movimento.
O punho reproduz sua pose autoral com correções nos extremos para preservar
os ajustes de cada carro; a distribuição de roll e o IK de contato continuam
ativos. Isso evita esticar a malha da palma enquanto os dedos já estão na
pose correta. A idle e os tempos de 0,22/0,28 s não são alterados.

Validação: `test_authored_shift_transition.py` verifica as duas Actions,
36 combinações de escala/volante/alavanca, poses intermediárias dos dedos,
reversibilidade, continuidade e contato final. `test_shifter_skin.py` aplica
as poses novas aos vértices reais da luva. A regressão nativa da embreagem
também cobre a alavanca à esquerda do Miramar e as fases de ida/volta no ator,
comparando posição e orientação na saída/chegada ao volante com o clip autoral.
`test_transition_skin.py` compara os vértices reais da luva com a malha
avaliada pelo Blender em nove poses de cada mão e verifica a deformação em
rotações de -170° a 170°. A referência é gerada sem modificar o `.blend` por
`tools/export_shift_skin_reference.py`.
