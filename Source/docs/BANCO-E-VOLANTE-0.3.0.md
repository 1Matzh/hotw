# Banco suspenso e estabilidade das mãos — 0.3.0 beta

O Percheron tem movimentos de cabine e banco independentes do chassi. O vínculo anterior de Body usava `getPosition()` e a orientação geral do veículo. Isso mantinha o personagem imóvel em relação ao chassi, atravessando o banco durante a oscilação da cabine.

`seatAnchor` agora procura a referência física do assento do motorista em `occupantSlotsById` e `cameraRefNodes`. Usa os três nós fixos `ref/left/back` do banco, sem usar o nó móvel da cabeça, a direção da câmera ou o personagem oficial. A pose é capturada nesse referencial mantendo sua posição e orientação iniciais. Nos quadros seguintes, o corpo acompanha a translação e a rotação do banco. Veículos sem essa referência mantêm o comportamento rígido anterior.

A seleção ocorre no vínculo inicial; durante a renderização são consultados somente três nós. São preservados o filtro contra transforms provisórios no root, as três amostras estáveis, a reentrada no veículo e a invalidação por reconstrução do JBeam. Referências degeneradas não são convertidas em poses inválidas.

Nós pertencentes ao próprio ocupante genérico são excluídos: o pequeno gizmo interno da câmera pode flexionar independentemente do banco. Essa distinção foi confirmada na regressão do Scintilla; ele conserva o vínculo rígido anterior, enquanto o Percheron usa os nós próprios do assento.

As mãos continuavam usando a direção vertical do chassi para reconstruir a orientação do volante a cada quadro. Com a cabine oscilando separadamente, isso alterava o contato mesmo com o volante parado. A direção vertical canônica agora é capturada no espaço local da coluna e acompanha sua transformação física. O renderer completo e as câmeras do editor usam a mesma referência. Não foi adicionado filtro temporal ou atraso.

## Configurações do autor

Foram importados os arquivos pessoais salvos em 19/10/2026:

- `body.json`: pose do Percheron em `bodyDefaults.json`; total de seis veículos.
- `hands.json`: ajuste de `percheron_steer` em `handsDefaults.json`; total de 25 volantes.
- `feet.json`: acelerador, freio e embreagem do Percheron em `feetDefaults.json`; total de nove calibrações de pedal.

Os valores importados foram comparados diretamente com os arquivos pessoais, incluindo posição, rotação e contato. As cinco poses anteriores de Body, os 24 volantes anteriores, as seis calibrações anteriores dos pedais e a pose base compartilhada foram preservados.

## Validação

`test_seat_anchor.py` cobre movimento independente do banco, inclinação/rolagem, assento do motorista à direita, pose inicial inalterada, reentrada, referência inválida e limite de três leituras por quadro. `test_wheel_frame.py` verifica contatos locais estáveis com eixos de malha distintos e movimento independente da cabine. Os testes de IK, mãos independentes de Body, câmera do editor, head look, pedais, persistência e ausência de relatórios periódicos também passaram.

O teste nativo usa o Percheron no smallgrid, aplica velocidade inicial de 18 m/s e freia, excitando as suspensões de cabine e banco. Mede a posição do personagem no referencial físico do banco e os punhos nativos no referencial do volante real. Não substitui as definições do caminhão e não altera calibrações pessoais.

- `Source/experiments/hand-anchor-0.3.0-suspended-seat-verified-20261019-140317/result.json`: 1.042 amostras; movimento independente de aproximadamente 10,6 cm e 4°; desvio máximo do corpo em relação ao banco de 0,002 mm.
- `Source/experiments/hand-anchor-0.3.0-truck-grip-baseline-20261019-140752/result.json`: reproduziu a tremida, com desvio máximo de 3,53 mm dos punhos em relação ao volante. O pivô auxiliar não apresentou deslocamento relativo; a origem do problema estava na orientação.
- `Source/experiments/hand-anchor-0.3.0-truck-grip-fixed-20261019-141056/result.json`: 1.333 amostras; desvio máximo de 0,0532 mm dos punhos, com aproximadamente 9,85 cm de movimento independente e 4° de inclinação. Uma construção do personagem; contato dos pés e poses nativas das mãos preservados.
- `Source/experiments/hand-anchor-0.3.0-seat-grip-final-20261019-142136/result.json`: 33 verificações aprovadas no Scintilla, incluindo edição/salvamento, reset, Body/Hands independentes, cabeça, câmeras, interface real e troca de personagem. O relatório confirma o fallback rígido para o carro sem referência própria do banco.
- `Source/experiments/hand-anchor-0.3.0-truck-seat-grip-release-20261019-142551/result.json`: build final confirmada no Percheron, com 1.088 amostras, referência própria do banco, aproximadamente 9,72 cm/4° de movimento independente e desvio máximo de 0,0433 mm dos punhos. Instalação verificada por SHA-256 `ad6d24cd89d7f4bec55c31df872756fb2f0b0f4642190e7961143375b9e70e20`.

Para repetir: `build_hand_anchor_validation.py Dist/handsonthewheel-beta-0.3.0.zip --seat` e `Run-HandAnchorValidation.ps1 -Variant 0.3.0-truck-grip`. O runner guarda e restaura o ZIP e os settings. O harness fica exclusivamente no ZIP temporário de teste.
