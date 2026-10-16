# Mãos independentes da posição do corpo

Correção da 0.2.2 e da 0.3.0. A 0.2.2 mantém as otimizações de desempenho da 0.2.1 e os mesmos assets da 0.2.0; os personagens adicionais continuam exclusivos da 0.3.0.

## Causa e alteração

`animatedActor.draw` aplicava a posição e a rotação de Body ao frame usado para os contatos das mãos e para o editor. `seatAnchor` também aplicava esses ajustes ao personagem. Assim, o alvo das mãos se deslocava com o corpo, em vez de permanecer no volante; abrir ou atualizar o editor mantinha esse referencial incorreto.

No corpo completo, `animatedActor` agora entrega a referência do volante em coordenadas mundiais, sem os ajustes de Body. `seatAnchor` continua aplicando esses ajustes apenas ao corpo. `fullBodyRenderer` converte o contato do volante para o referencial do corpo e o IK adapta os braços, esticando quando necessário. A referência continua acompanhando o volante físico quando a coluna se desloca em uma colisão. O backend legado de braços separados conserva seu comportamento anterior.

A alteração não introduz consultas de geometria, geração de modelos ou relatórios periódicos. O formato das calibrações não muda e os valores salvos não são regravados automaticamente. Perfis que tenham compensado manualmente o defeito anterior podem precisar de um retoque na posição das mãos.

## Validação

- `test_hand_body_anchor.py`: reproduz o defeito antes da correção e passa depois; usa a biblioteca matemática do BeamNG, combina translação/rotação de Body, ângulos de direção e deslocamento físico do volante.
- Regressões de `test_animated_actor.py`, `test_full_body_rig.py` e `test_clip_ik.py`: animação, cotovelos, regrip, editor, contatos e continuidade do corpo.
- `build_hand_anchor_validation.py ARQUIVO.zip` e `Run-HandAnchorValidation.ps1 -Variant VERSAO`: pacote separado e autorizado por requisição com prazo. No motor, move e gira Body nos dois sentidos, salva, reabre o editor, altera a posição da mão esquerda e a rotação da direita, salva novamente e reseta o carro. Compara as transformações nativas com os alvos do volante, com tolerância de 2 mm. A instalação e as configurações originais são restauradas ao final.

Resultado em 16/10/2026: ambas as versões passaram nas nove verificações nativas com Scintilla. O maior erro medido entre punho nativo em coordenadas mundiais e alvo calibrado foi inferior a 0,11 mm, e o reset manteve uma única construção do personagem. Evidências locais, fora do Git e da build:

- 0.2.2: `Source/experiments/hand-anchor-0.2.2-20261016-124315/result.json`.
- 0.3.0: `Source/experiments/hand-anchor-0.3.0-20261016-124729/result.json`.

A 0.2.2 altera somente `animatedActor.lua` e os três identificadores de versão em relação ao ZIP publicado da 0.2.1. Na 0.3.0, os modelos e as configurações de personagens permanecem iguais; somente a referência das mãos muda.

## Próximo trabalho: pedais

Investigar separadamente a queda temporária de FPS durante a descoberta dos pedais, reproduzindo no Nissan Silvia S15 manual. A suspeita atual diz respeito à fase inicial de descoberta, diferente da medição de desempenho estável da 0.2.1. Priorizar a correção do custo; uma notificação de busca e possível queda de FPS é apenas alternativa se o custo não puder ser resolvido. Rever também a chave das calibrações para compartilhar a configuração por pedal, como acontece com os volantes. Essas mudanças não fazem parte da correção urgente das mãos.
