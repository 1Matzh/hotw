# Retomada da pegada — 30/09/2026

## Causa e ajuste

O retorno do IK começava em 285° para as duas mãos e só terminava em 345°. A mão que volta ao topo retomava a pegada antes disso na animação original; nesse intervalo ela ainda seguia a posição da animação com o deslocamento de calibração, sem a correção do contato físico com o aro.

O retorno agora tem tempos próprios por mão e direção:

| Papel na transferência | Giro positivo | Giro negativo |
| --- | --- | --- |
| Mão que volta ao topo primeiro | L: 240°–270° | R: 240°–270° |
| Mão que volta depois | R: 300°–330° | L: 270°–300° |

Os intervalos usam interpolação suave. A primeira mão tem contato completo a partir de 270°; a outra permanece solta nesse ângulo e fecha depois. A posição usa o centro físico do aro de `grip.json`, com a orientação original do punho e as calibrações salvas. As fases de pegada inicial e soltura anteriores a 240° são preservadas.

## Natural elbows

A opção continua funcional. Ela liga a compensação do ombro quando o alvo fica além do alcance necessário para conservar a dobra definida por Elbow bend. Esse mecanismo é diferente das antigas restrições artificiais do polo do cotovelo, removidas anteriormente. Em alvos próximos, ativar/desativar pode não produzir diferença. A opção foi mantida e o teste compara as correções de alcance com ela ligada e desligada.

## Validação

`test_clip_ik.py` verifica a rotação original nos 100 quadros, a conservação dos comprimentos dos ossos, contato inicial e retomada, a mão ainda solta em ±270°, previews e controles aditivos do menu. Confere também o efeito real de Natural elbows em um alvo distante.

A validação nativa captura a posição neutra e ±90°, ±240°, ±255°, ±270°, ±285°, ±300°, ±330° e ±355° no D-Series original e no volante compartilhado equipado no D-Series e Bolide. `verify_pose_report.py` confere o giro do prop, orientação dos punhos e alvos de pegada/transferência calculados independentemente do relatório do solver. O script restaura o pacote normal ao terminar e não regrava os perfis.

A evidência desta etapa fica em `Source/references/regrip-validation/`.

Validação concluída: os três casos passaram em todos os 17 ângulos capturados, incluindo ±270° e ±355°. O relatório final foi preservado em `Source/references/regrip-validation/report.json`. As capturas PNG temporárias foram removidas durante a limpeza solicitada do projeto e da pasta de usuário do jogo.
