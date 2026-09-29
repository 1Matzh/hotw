# Correções de alinhamento e pegada — 29/09/2026

## Referência e causas

As quatro imagens fornecidas, incluindo os dois comparativos do Assetto Corsa, orientaram a revisão: cotovelos baixos, sem abertura lateral excessiva, e mãos acompanhando o aro.

- O referencial injetado tinha uma exceção específica para `pickup_steer`. O Bolide usa outro eixo de giro, fazendo o mesmo volante produzir braços girados em 90°.
- O limite de 35° tratava pronação do antebraço como dobra do punho e rotacionava a luva para fora da orientação de contato.
- A mão inferior começava a soltar entre 65° e 105°, antes do ângulo das imagens. Seus dedos também continuavam reproduzindo a abertura do clip mesmo quando o IK mantinha o punho apoiado.
- O polo puramente lateral não impedia o cotovelo de subir. Exigir que ele ficasse sempre para fora do ombro também tornava algumas poses de braço cruzado impossíveis.

## Implementação

`wheelFrame.lua` monta um referencial sem giro de direção usando o eixo do prop neutro e o vetor vertical do veículo. O eixo Y aponta para o motorista; X/Z ficam no plano do volante. `animatedActor.lua` escreve os três eixos explicitamente na matriz nativa. O prop continua seguindo os nós da cabine e a origem original.

As duas mãos mantêm contato completo até 110°. O IK preserva posição, orientação e pose dos dedos durante a pegada; o contato cai gradualmente nas passagens de soltura. O giro axial é absorvido pelo antebraço, sem afastar a luva de seu alvo.

O cotovelo permanece na solução original quando possível. Quando necessário, o solver escolhe o ponto viável mais próximo no círculo de alcance, mantendo-o abaixo do punho e do próprio lado do corpo. Restrições diminuem durante a soltura. Alvos extremos sem solução anatômica recebem a menor violação possível, preservando comprimentos e alcance da mão.

O editor continua usando três sequências aditivas nativas. Não há geração de DAE durante o arraste. Os perfis do jogador não são regravados pela validação.

## Reprodução e evidência

- `test_clip_ik.py`: posição, orientação e dedos até ±105°, cotovelos nas posições salvas da D-Series, comprimentos dos ossos, malha/pesos intactos, preview e composição aditiva.
- `test_wheel_frame.py`: usa a matemática original do BeamNG para conferir eixos diferentes de malha, sinais de eixo e veículos inclinados.
- `test_animated_actor.py`, `test_runtime.py`, `test_wheel_settings.py`, `test_rig_cache.py`: reprodução, ciclo de vida, perfis e cache.
- `build_pose_validation.py` / `Run-PoseValidation.ps1`: pacote temporário com capturas neutras e a ±90°, medidos pelo ator, em D-Series original e no volante `steer_01a` equipado em D-Series/Bolide. O script restaura o ZIP normal ao terminar.
- `verify_pose_report.py`: compara o giro do ator com as matrizes dos props reais, o alinhamento vertical e a identidade/perfil do volante compartilhado.

As capturas e o relatório final ficam em `Source/references/pose-validation/`. O pacote de teste não faz parte do ZIP distribuído.

Perfis antigos com rotação manual de 90° usada para compensar o erro anterior precisam ter essa compensação removida em Arms. Ajustes manuais legítimos continuam sendo aplicados após o novo referencial.
