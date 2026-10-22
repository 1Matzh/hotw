# Compatibilidade com BeamNG.drive 0.40

Investigação em 19/10/2026, build 0.40.0.0 / 287428, para o HOTW 0.3.0 beta.

## Motorista oficial

O jogo usa `vehicles/common/passengers/occupant_generic.jbeam` de `content/vehicles/common.zip`. O tronco é um flexbody (`character_torso`), e a cabeça é um prop (`character_head`). A peça também fornece massa, física, câmera, entrada no assento e dados de ocupação. Apagar a peça ou impedir sua criação afetaria esses sistemas.

`lua/ge/extensions/gameplay/seatOccupants.lua` identifica cada ocupante por `partPath`. Seu `getSeats()` público informa qual assento é o do motorista, inclusive em veículos com direção à direita. O HOTW usa essa identificação para ocultar somente as duas malhas correspondentes enquanto seu próprio personagem estiver desenhando. Passageiros, pesos, câmeras, controles e arquivos originais do jogo são preservados.

A visibilidade é restaurada ao ocultar/desativar o HOTW, trocar de veículo, reiniciar a renderização ou descarregar a extensão. A preferência global de ocultar ocupantes também é respeitada. O jogo pode reaplicar a visibilidade em mudanças de câmera; por isso são conferidos somente os alphas das duas malhas por quadro. A busca dos assentos e a cópia da presença ficam restritas à troca do vínculo, sem buscas de geometria ou escrita em disco. O evento `onPlayerVehiclePresenceChanged` invalida o vínculo quando o jogador muda de assento no mesmo veículo.

## Câmera e catálogo

As câmeras internas agora podem se chamar `occupant.<seatId>`, por exemplo `occupant.FL`. Elas recebem o mesmo tratamento de `driver` e `enhanceddriver`: ocultar cabeça/pescoço e fechar a parte superior do tronco. Câmeras externas continuam exibindo a cabeça.

O catálogo foi regenerado dos JBeams oficiais instalados: 81 malhas e 382 definições de volante, incluindo `percheron_steer`. Nenhum dos 80 perfis anteriores foi removido. Essa atualização identifica o novo volante, sem inventar uma calibração manual do autor. O exportador aceita os comentários `//` que passaram a aparecer nas traduções da 0.40.

O importador emite `Imposter script is complex and not supported` ao reconhecer o controlador TorqueScript associado ao binário temporário. A renderização e a atualização dos ossos funcionaram nos testes nativos. Separar o callback não eliminou a mensagem; remover a associação ao binário quebrou a atualização dos ossos. Essas tentativas foram descartadas. O controlador original permanece, e essa mensagem do importador continua sendo uma limitação conhecida.

## Motion blur: investigação original da 0.3.0

Atualização da 0.4.0: a restauração por máscara autorizada do PMDepthMask V025
foi integrada. Veja [MOTION-BLUR-MASK.md](MOTION-BLUR-MASK.md) para o mecanismo,
escopo e limites. A investigação abaixo descreve o estado da 0.3.0.

O problema foi reproduzido no Scintilla a aproximadamente 118 km/h, com `PostFXMotionBlurEnabled=true`, intensidade 1,5 e blur do veículo do jogador ativado. O volante permaneceu nítido, enquanto as mãos do HOTW borraram. A captura com o efeito desativado confirmou que o defeito não era da textura ou da pose.

O caminho de renderização é diferente:

- O personagem oficial usa o próprio veículo. Em `shaders/common/material/shadergen/defaultMat.hlsl`, o caminho `MFT_FlexMeshPropVelocity` usa os transforms anteriores do veículo/props e o histórico dos vértices dos flexbodies. Ele escreve os vetores usados pelo motion blur e pelos efeitos temporais.
- O personagem do HOTW é um `StaticShape` separado, com animação esquelética nativa e posição atualizada a cada quadro. Ele não participa desse histórico de movimento do veículo. A reprojeção de cenário estático trata o motorista como se estivesse parado no mundo, produzindo movimento falso em relação à câmera que acompanha o carro.

Foi testado `StaticShape:setVelocity(vehicle:getVelocity())` em cada quadro. O getter nativo continuou retornando `{0,0,0}`, e o borrão persistiu. Essa tentativa está somente no harness de investigação, não no mod distribuído.

Uma correção completa precisa fornecer histórico de movimento válido para a malha animada, integrando sua renderização ao caminho dinâmico do veículo ou a uma API equivalente do motor. Não basta copiar o material do ocupante ou mudar o ponto de contato do personagem. A API de props exposta ao Lua não oferece os mesmos controles esqueléticos usados pelo renderer atual; substituir o personagem por um prop rígido perderia a animação. Não foi encontrada nesta investigação uma chamada pública que conecte o `StaticShape` existente ao buffer de velocidades do veículo.

O pacote mantém o aviso existente e não altera as opções gráficas do jogador. A compatibilidade com a 0.40 e a ocultação do motorista oficial não devem ser anunciadas como correção do motion blur.

## Evidências

- `Source/experiments/hand-anchor-0.3.0-040-motion-20261019-124402/result.json`: teste nativo, câmera de ocupante, supressão por assento e tentativa de velocidade. Capturas `hotw_040_static.png`, `hotw_040_velocity.png` e `hotw_040_no_blur.png` na mesma pasta.
- `Source/experiments/hand-anchor-0.3.0-040-general-ui-20261019-125336/result.json`: 33 verificações aprovadas, incluindo Body/Hands independentes, edição e salvamento, reset sem reconstrução do personagem, cabeça, câmera externa, Enhanced Interior Camera, interface real e troca entre piloto original/Ada. Maior erro de mão: aproximadamente 0,115 mm.
- `Source/experiments/hand-anchor-0.3.0-040-pedals-verified-20261019-130426/result.json`: Percheron manual e Pigeon aprovados, com acelerador/freio/embreagem, contato nativo da ponta do pé, edição, salvamento, troca para Brian e reset sem reconstruir o personagem. Zero buscas e zero medições de geometria; nenhuma gravação automática de calibração. O verificador considera os pontos de contato dos presets oficiais, sem supor que a posição inicial tenha deslocamento zero.
- `Source/experiments/hand-anchor-0.3.0-040-release-check-20261019-130652/result.json`: conferência final aprovada, com 33 verificações e compilação adicional dos painéis de personagem/cores pelo compilador real da 0.40. O pacote final mantém o controlador de esqueleto original.
- 39 scripts de regressão passaram. Três testes que criam diretórios temporários precisaram ser repetidos fora do sandbox; o teste do catálogo passou após atualizar os dados oficiais para a 0.40.

Os testes nativos usam a instalação atual, incluindo mods existentes; erros de outros mods no log não equivalem a erros do HOTW. Não houve benchmark comparativo de FPS ou validação de VR/split-screen.

O harness temporário é criado por `build_hand_anchor_validation.py ARQUIVO.zip --compat-040`. A regressão geral usa `--head-look`; a de pedais oficiais usa `--pedal-props --official-pedals`. Executar o ZIP de teste com `Run-HandAnchorValidation.ps1`, que restaura o mod e os settings ao terminar. Os scripts de teste nunca entram no ZIP de distribuição.

Referências oficiais: [anúncio da 0.40](https://www.beamng.com/game/news/blog/beamng-drive-v0-40/) e [notas da versão](https://beamng.com/game/news/patch/beamng-drive-v0-40/). A análise de renderização acima foi feita nos arquivos instalados do jogo.
