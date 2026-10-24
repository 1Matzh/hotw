# Animação e ajustes — 0.4.0 beta

Em **Body → Animation**, as preferências são salvas em `settings/hotw/interface.json`, sem alterar calibrações de corpo, volante, pedal ou alavanca.

- **Look straight ahead** começa ligado. A cabeça usa a frente e o eixo vertical do veículo, compensando a rotação de Body e a inclinação lateral original da cabeça. **Head follows camera** começa desligado. Os dois podem ficar ligados: nesse caso a cabeça acompanha somente os lados, sem seguir a altura da câmera. Com Look straight ahead desligado, o acompanhamento também inclui cima/baixo.
- **Head tilt** ajusta de −30° (olhar para baixo) a +30° (olhar para cima), inclusive com acompanhamento desligado. Os limites do pescoço continuam ativos.
- **Steering animation**, **Pedal animation** e **Gear shift animation** controlam independentemente os gestos de condução. Desligar os pedais mantém os pés na posição atual, presos à cabine. Desligar as trocas cancela gestos em andamento e ignora eventos seguintes. Os editores continuam mostrando suas prévias, mesmo com a animação correspondente desligada.
- **Leg extension** começa em 0%, restaurando a postura anterior. Valores maiores liberam gradualmente o joelho para contatos distantes; 100% usa a extensão adaptativa com dobra mínima de 12°. O quadril e os contatos dos pés continuam nos mesmos alvos.

## Salvamento de Hands

Alternar **Editing target** preserva os ajustes pendentes do volante e da alavanca. A prévia da alavanca fica suspensa ao voltar ao volante, sem perder sua sessão. **Save**, em qualquer alvo, grava ambos; **Cancel** ou sair de Hands descarta os ajustes pendentes. Body continua com salvamento separado, e as alavancas continuam separadas por malha e mão em `hands.json`. Se o salvamento do volante falhar, a sessão da alavanca permanece aberta para nova tentativa.

## Piccolina

As alavancas originais de quatro e cinco marchas usam uma única flexbody com os grupos `autobello_shifterbase_M` e `autobello_shifterboot_M`. O nó móvel superior `sh_l3`, em `[0, -0.43, 0.613]` no JBeam instalado, pertence ao segundo grupo. A busca agora aceita esse grupo e mantém somente seus membros, sem selecionar base, transmissão ou carroceria. Isso também funciona após a otimização que remove `node.group`, e recupera metadados vazios de versões anteriores quando a identidade do grupo ainda está disponível.

## Troca de veículos

O corpo completo já mantém um único ator e o oculta durante a troca; não é destruído a cada Tab. Ainda há preparação da animação quando a calibração muda. A ativação agora reaproveita o arquivo e a preparação existentes quando os valores calibrados são iguais, mesmo entre veículos diferentes. As sessões de edição continuam sendo invalidadas ao mudar de veículo. Não foi implementado um motorista permanente por veículo nem medido um ganho geral de FPS nesta revisão.

## Validação local

- `test_visibility_options.py`: compatibilidade das preferências antigas, novos padrões, opções independentes e rejeição de valores inválidos.
- `test_pedal_pose.py`: limites anteriores por padrão, extensão opcional nos nove personagens em três escalas, continuidade, contatos e congelamento relativo à cabine.
- `test_leg_skin.py`: deformação axial e punhos da calça em 60 poses, com extensão ligada/desligada.
- `test_head_look.py`: limites e suavização, sinais de inclinação e alinhamento à frente/vertical do veículo com Body rotacionado.
- `test_hands_workspace.py`: sintaxe dos scripts Vue, Save pelos dois alvos, falha de salvamento e descarte de sessão suspensa ao sair de Hands.
- `test_shifter_targets.py`, `test_shift_animation.py`, `test_animated_actor.py` e `test_lever_settings.py`: Piccolina 4M/5M, eventos de troca, opções desligadas e prévia manual independente.
- `test_wheel_settings.py`: reaproveitamento de preparação entre veículos com a mesma configuração, sem perder as regras de propriedade/salvamento.

## Replays

As novas gravações preservam as trocas de alavanca, seletores automáticos e borboletas. Um prop invisível registra a transação detectada pelo observador do câmbio no próprio replay, sem arquivos auxiliares nem mudanças nos controles do carro. Na reprodução, os gestos usam o tempo gravado, param com a pausa e são limpos ao saltar na linha do tempo ou trocar de arquivo. Eventos ao vivo não são aplicados sobre a reprodução.

Gravações anteriores podem recuperar os gestos pelo movimento dos props da alavanca ou borboletas, quando esses dados existem. Elas não contêm o novo canal de eventos; a recuperação completa pode exigir uma nova gravação. A opção **Gear shift animation** também vale durante o replay.

`test_replay_shifts.py` cobre cinco tipos de câmbio, fases de contato/soltura, pausa, tempo gravado, saltos, troca de arquivo, isolamento dos eventos ao vivo, animação desabilitada e props de gravações antigas. `game_replay_shift_validation.lua` é o teste temporário de gravação/reprodução no motor do jogo.

Validação nativa em 24/10/2026: Bolide com quatro trocas reais, ETK K-Series com quatro seleções reais e duas transições M1/M2 controladas no observador DCT, e Aurata com quatro seleções reais. Os 14 eventos reapareceram uma única vez nos replays a meia velocidade, com pausa, retorno das mãos e saltos para frente/trás. As poses nativas acompanharam o IK. A configuração de ETK usada não expõe borboletas ao detector; a animação específica dos dedos nas borboletas foi validada pelos testes Lua/rig. O teste restaurou a instalação normal e as configurações, removendo suas próprias gravações.

## Organização do menu

Animation agrupa Head, Driving e Leg posture. Os atalhos de categoria usam somente ícones, distribuídos igualmente por toda a largura, com nome no tooltip e no rótulo acessível. Os títulos mantêm o texto e o mesmo ícone do atalho, incluindo Position/Rotation, Setup, Colors e as categorias de Debug. A navegação continua fixa durante a rolagem e não fecha a sessão de edição.
