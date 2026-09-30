# Correções de alinhamento e pegada — 29/09/2026

## Referência e causas

As imagens fornecidas do Assetto Corsa orientaram a revisão de alinhamento e pegada. O comparativo posterior mostrou que prender também a rotação da luva ao volante apagava a articulação natural do punho: a mão superior virava sobre o aro, ocultando o dorso.

- O referencial injetado tinha uma exceção específica para `pickup_steer`. O Bolide usa outro eixo de giro, fazendo o mesmo volante produzir braços girados em 90°.
- O limite de 35° tratava pronação do antebraço como dobra do punho e rotacionava a luva para fora da orientação de contato.
- A mão inferior começava a soltar entre 65° e 105°, antes do ângulo das imagens. Seus dedos também continuavam reproduzindo a abertura do clip mesmo quando o IK mantinha o punho apoiado.
- O primeiro alvo de palma confundia o raio externo normalizado de 0,19 m com o centro da seção do aro e ignorava seu avanço axial de cerca de 0,068 m em relação ao pivô. A posição neutra era preservada, mas ao inclinar o punho o dorso da luva atravessava o aro.
- O polo puramente lateral não impedia o cotovelo de subir. Exigir que ele ficasse sempre para fora do ombro também tornava algumas poses de braço cruzado impossíveis.

## Implementação

`wheelFrame.lua` monta um referencial sem giro de direção usando o eixo do prop neutro e o vetor vertical do veículo. O eixo Y aponta para o motorista; X/Z ficam no plano do volante. `animatedActor.lua` escreve os três eixos explicitamente na matriz nativa. O prop continua seguindo os nós da cabine e a origem original.

As duas mãos mantêm contato completo até 110°. A orientação global do punho vem da animação original em todos os quadros, com a calibração manual de rotação aplicada sobre ela. O IK não determina essa orientação.

O alvo de contato fica no centro da seção real do aro original. `export_grip_reference.py` usa as articulações dos dedos médio e anelar para localizar a região de pegada e ajusta um círculo às amostras da malha do volante BMW 1M original. O raio até o centro do aro é cerca de 0,171 m, com profundidade de 0,067–0,069 m no referencial normalizado. `grip.json` guarda os contatos e as amostras usadas; o jogo não precisa acessar a instalação do Assetto. Esse ponto acompanha o giro do volante. A posição do punho é compensada pela rotação original da mão para que recuperar a articulação natural não afaste a pegada do aro. A posição neutra salva permanece igual; os dedos mantêm a pegada fechada enquanto há contato, com transição para a animação na soltura.

Foram removidos o giro axial forçado do antebraço e as restrições que impunham cotovelo baixo e lateral. O solver de dois segmentos usa o plano de dobra da pose original, preserva os comprimentos dos ossos e mantém a compensação de alcance existente em Arms. Renderização e depuração usam a mesma função de resolução.

O editor continua usando três sequências aditivas nativas. Não há geração de DAE durante o arraste. Os perfis do jogador não são regravados pela validação.

## Reprodução e evidência

- `test_clip_ik.py`: rotação original nos 100 quadros, contato da palma e dedos até ±105°, posições salvas da D-Series, comprimentos dos ossos, malha/pesos intactos, preview e composição aditiva. Confere a pegada contra a seção física do aro, a compensação da mão superior nas duas direções e que a articulação original difere em mais de 30° da rotação rígida descartada nas poses próximas de ±90°.
- `test_wheel_frame.py`: usa a matemática original do BeamNG para conferir eixos diferentes de malha, sinais de eixo e veículos inclinados.
- `test_animated_actor.py`, `test_runtime.py`, `test_wheel_settings.py`, `test_rig_cache.py`: reprodução, ciclo de vida, perfis e cache.
- `build_pose_validation.py` / `Run-PoseValidation.ps1`: pacote temporário com capturas neutras, a ±60° e a ±90°, medidos pelo ator, em D-Series original e no volante `steer_01a` equipado em D-Series/Bolide. O script restaura o ZIP normal ao terminar.
- `verify_pose_report.py`: compara o giro do ator com as matrizes dos props reais, o alinhamento vertical e a identidade/perfil do volante compartilhado. Compara também a orientação calculada do punho com o clip importado e verifica o contato da palma contra o alvo calculado independentemente a partir da seção real do aro e do perfil salvo. As matrizes dos ossos renderizados não estão expostas pela API do jogo; a conferência visual usa as capturas nativas.

As capturas da orientação original ficam em `Source/references/natural-grip-validation/`; a revisão do contato físico usa `Source/references/rim-contact-validation/`. A evidência da correção anterior permanece em `Source/references/pose-validation/`. A nova validação contém 15 capturas: posição neutra e ±60°/±90° nos três casos. A inspeção visual confirmou a mão superior à frente do aro, com o dorso livre da interseção anterior, nas duas direções. Os perfis salvos mantiveram o mesmo SHA-256 antes e depois do teste; o pacote normal instalado é idêntico ao ZIP em Dist. O pacote de teste não faz parte do ZIP distribuído.

Perfis antigos com rotação manual de 90° usada para compensar o erro anterior precisam ter essa compensação removida em Arms. Ajustes manuais legítimos continuam sendo aplicados após o novo referencial.

Após a limpeza de 30/09/2026, os relatórios JSON foram preservados e as capturas PNG temporárias foram removidas. A validação mais recente, incluindo a retomada em ±270°, está em `Source/references/regrip-validation/report.json`.
