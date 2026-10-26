# Idle autoral — 0.4.1 beta

Fonte: `Animation/HOTW_Idle/HOTW_Idle_300_Frames.blend`, Action
`HOTW • Idle • 300 frames • LOOP`. São 300 amostras a 30 fps, com extremos
iguais; o período entre os frames 1 e 300 é 299/30 s. O exportador
`tools/export_idle_animation.py` registra o hash do arquivo e não o modifica.

`hotw/rigged/idle.json` contém apenas as trilhas com movimento. Posição e
quaternion preservam as rotações muito pequenas e evitam erros de precisão
na interpolação de matrizes próximas da identidade. A interpolação usa o
arco mais curto e normaliza os quaternions a cada amostra.

`idleAnimation.lua` carrega o clip uma vez. Movimentos dos braços são deltas
globais relativos à pose inicial; os dedos usam deltas locais para manter
o comprimento das falanges e os ajustes existentes. A própria animação
mantém os punhos na mesma posição/orientação. A pose idle alimenta o solve
normal do volante; pescoço/cabeça recebem o movimento após o direcionamento
do olhar. O torso e os pedais permanecem sob seus controles atuais.

A idle da mão em troca de marcha perde peso durante a transição e fica
zerada no contato com a alavanca ou no pico da animação de paddle. A outra
mão continua em idle. Os editores de corpo/mãos, pés e alavanca suspendem
a idle e seu relógio para permitir uma calibração estática.

O relógio usa tempo simulado, acompanhando pausa e câmera lenta. Em replay,
a fase vem da posição da gravação, inclusive ao buscar para frente/trás.
Trocar/resetar o veículo ou o personagem reinicia a idle. Não há reconstrução
da malha, gravação em disco ou geração de skeleton de debug por ciclo.

`tests/test_idle_animation.py` cobre 81 poses com escalas e ângulos de volante,
emenda do loop, punhos, dedos, membros fixos, prioridade das marchas/paddles,
edição, pausa e replay. A regressão nativa da embreagem também verifica um
ciclo completo da cabeça no ator, os punhos e a ausência de reconstrução.
