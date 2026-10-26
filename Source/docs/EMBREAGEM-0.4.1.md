# Antecipação pela embreagem — 0.4.1 beta

Em câmbios manuais com pedal de embreagem e alavanca detectados, o motorista
leva a mão à alavanca quando o jogador pressiona a embreagem. A mão acompanha
o alvo IK e fica na alavanca enquanto o pedal estiver pressionado. A troca
aproveita a mesma transação, sem outra ida ao câmbio. Soltar a embreagem sem
trocar de marcha também devolve a mão ao volante; uma troca ainda em andamento
mantém a mão até terminar. Vale para alavancas à esquerda e à direita.

Não há nova opção: a preferência **Gear shift animation** controla também
essa antecipação. Automáticos, DCT, CVT e sequenciais mantêm o comportamento
anterior. Sem alavanca ou sem pedal real no veículo, a antecipação não começa.
Teclado, controle e pedal de volante usam o mesmo comando de embreagem do jogo.

## Entrada e segurança

- O observador usa `electrics.values.clutch_input`, que vem do comando do
  jogador. `clutch` também inclui a assistência automática e não é usado.
- A detecção reutiliza `pedalTargets.hasClutch`; uma posição de pé em repouso
  não é tratada como um pedal instalado.
- O alcance começa em 25% do curso; a liberação abaixo de 10% evita oscilações
  de um pedal analógico na proximidade do limiar.
- O observador renova a preparação a cada 80 ms. Perda de mensagens, reset,
  edição ou desativação da animação não deixam a mão presa na alavanca.
- Não há troca de marcha automática nem alteração do câmbio pelo HOTW.

## Replay e configurações anteriores

A preparação usa a fase 0 no mesmo prop invisível de replay, preservando as
fases 1–3 já existentes. Novas gravações incluem a espera na embreagem;
gravações antigas continuam funcionando com os dados que contêm. Pausa,
velocidade acelerada e seek não repetem uma preparação antiga.

Os formatos de `body.json`, `hands.json`, `feet.json` e preferências permanecem
compatíveis. O instalador atualiza o ZIP para `hotw-0.4.1.zip`, remove cópias
anteriores da pasta de mods e preserva as configurações pessoais e backups.

## Validação

- Lógica real Lua: lados esquerdo/direito, espera longa, troca única,
  cancelamento sem troca, ruído analógico, embreagem automática, ausência de
  pedal/alavanca, edição, reset, desligamento e mensagens interrompidas.
- Codec de replay: preparação, pausa, aceleração, retorno e seek; regressão
  dos cinco tipos de câmbio e das gravações antigas.
- BeamNG 0.40.3: Bolide 350 e ETK K-Series kc4_250_M com os comandos reais
  `input.event('clutch',...)` e `shiftToGearIndex(2)`. Os dois anteciparam,
  seguraram por mais de seis segundos, cancelaram sem troca e retornaram
  uma única vez após trocar. A pose nativa e o contato IK foram conferidos.
- ETK kc8_ttsport_DCT: não antecipou a mão ao receber comando de embreagem.
- Relatório nativo: `Source/experiments/clutch-0.4.1/result.json`.

O runner usa um pacote temporário, restaura as preferências do jogador e
reinstala o pacote normal ao terminar. Os testes não incluem um pedal físico
conectado; os comandos entram na mesma VM de veículo usada pelo controle real.
