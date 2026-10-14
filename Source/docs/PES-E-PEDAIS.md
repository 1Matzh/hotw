# Pés e pedais — beta 0.2.0

O personagem continua sendo um único StaticShape, com a malha e os 55 ossos originais. O quadril e a dobra sentada permanecem como referência. Os pés se posicionam diretamente nos pedais; o joelho acompanha levemente o deslocamento lateral do tornozelo, e a canela gira para manter a ligação com o pé. Não há ossos novos nem remapeamento dos pesos da skin.

## Comportamento

- O pé esquerdo acompanha a embreagem equipada, inclusive quando ela está solta. Sem embreagem, descansa 12 cm mais à esquerda no referencial da cabine, preservando a orientação original da bota; não assume o freio. Uma embreagem ainda aguardando reconhecimento mantém o repouso original até o contato estar pronto.

- O pé direito fica no acelerador por padrão. O freio tem prioridade quando acionado, inclusive se ambos estiverem pressionados. Histerese de 3% para começar e 1% para terminar evita oscilações perto do zero.

- A transferência entre acelerador e freio dura aproximadamente 0,14 s, interpolando diretamente a posição e a orientação dos dois pedais. Com apenas um pedal reconhecido, o pé direito fica nele.

- Posição e orientação vêm de `getLiveTransformWorld()` do prop realmente equipado; `getDataValue()` decide a transferência. Não há eventos de input simulados, consulta assíncrona à física ou alteração dos pedais.

- Replay usa o tempo da gravação para a transferência. Pausa mantém a pose; saltos de tempo ou troca de replay colocam o pé no destino atual, sem terminar uma transferência de outro trecho.

- Reset descarta os vínculos dos pedais, mas reaproveita o personagem carregado. O debug e a malha usam a mesma pose; Targets/Values incluem os contatos dos pés.

- O joelho acompanha 35% do deslocamento lateral do tornozelo em relação à pose sentada, limitado a 6 cm por lado. Não recebe deslocamento vertical/longitudinal nem uma nova dobra completa. A coxa aponta do quadril fixo ao joelho ajustado; a canela mantém a compensação de orientação usada anteriormente. O pé em repouso não recebe esse ajuste.

## Contatos e skins

`hotw/pedalContacts.json` contém 137 registros medidos das superfícies dos pedais oficiais em metros locais, sem incluir o pivot novamente. O runtime transforma esses vetores pelo prop a cada frame; não lê geometrias nem grava arquivos nessa etapa. Hastes, braços auxiliares e freio de estacionamento não são escolhidos como apoio. Quando existem pads separados, eles têm prioridade.

Pedais desconhecidos são identificados pelos props de `throttle`, `brake` e `clutch`, incluindo os aliases `*_input`. `pedalGeometry.lua` mede as faces da malha equipada, sem depender de uma lista de marcas ou de nomes específicos de mods. Malhas XML e Cached Collada são suportadas, inclusive arquivos binários com extensão `.dae`. Para Cached Collada comprimido, o próprio motor extrai os pedais para uma malha temporária pequena; os objetos de leitura não têm colisão, ficam fora da cena visível e são apagados depois. As malhas do veículo e o rig do personagem permanecem intactos.

A descoberta ocorre em `onUpdate`, um arquivo por atualização, fora do renderizador do personagem. O resultado fica em memória por diretório e malha durante a sessão. Reset e troca de configuração reutilizam os contatos encontrados; novos pedais recebem uma nova descoberta. Enquanto ela termina, os pés mantêm o repouso da cabine. Os contatos oficiais e as configurações pessoais existentes têm prioridade. Não há dependência externa de descompressão na build.

`hotw/rigged/feet.json` contém o ponto de contato da ponta da sola, direção dos dedos e normal superior de cada bota, relativos ao osso `RIG_Hill`. A normal vem da maior superfície inferior e o contato é medido na faixa final de 8 mm da sola. Quando a ponta pertence a uma seção curva separada, mais de 3 cm à frente da superfície plana principal, a medição inclui as faces inferiores dessa seção. Isso corrige a bota esquerda, cuja ponta real ficava cerca de 9 cm além do contato anterior. O contato direito já correto é preservado. Ambos os pés usam o mesmo solver e ajustes de posição/rotação em torno da ponta. Novas skins devem regenerar esses dados juntamente com o padrão de visibilidade descrito em [SKINS-E-VISIBILIDADE.md](SKINS-E-VISIBILIDADE.md).

A medição dos pedais pondera a largura lateral das superfícies. Isso evita escolher uma haste estreita com grande área plana no lugar do pad curvo ou dividido em várias faces, como acontecia no freio do ETK.

Para regenerar os contatos com os arquivos oficiais instalados:

```powershell

python Source/tools/export_pedal_contacts.py --game 'G:/SteamLibrary/steamapps/common/BeamNG.drive'

```

O exportador lê DAE e, nos veículos que oferecem apenas malhas compiladas, CDAE. O leitor segue o [formato oficial de Cached Collada](https://documentation.beamng.com/modding/file_formats/cdae/). Arquivos CDAE comprimidos requerem `zstandard` no ambiente de desenvolvimento; essa dependência não participa da build nem do runtime do mod.

Pedais desconhecidos mantêm a perna em repouso até a descoberta automática ou uma calibração manual. Um mod de veículo pode fornecer `hotwPedalContact` no prop; alternativamente, registros de superfície por nome de malha podem ser fornecidos em `settings/hotw/pedals.json`. Esse formato continua compatível com o editor. O arquivo pessoal nunca é substituído pelo instalador. Recarregue a extensão após alterar o arquivo fora do jogo.

```json

{

  "pedals": {

    "example_pedal_pad": {

      "position": [0, 0.02, -0.15],

      "normal": [0, 1, 0],

      "forward": [0, 0, 1]

    }

  }

}

```

Os vetores do exemplo são ilustrativos. `position` aponta para a superfície do pad, `normal` aponta para o motorista e `forward` indica a direção dos dedos ao longo do pad. Vetores inválidos ou quase paralelos são ignorados.

## Editor dos pés

Pausa → Mods → HOTW Settings → **Feet** oferece o mesmo padrão de edição das mãos: Editing mode, grid, profundidade/twist, Move/Rotate e Fine adjustment. Em **Editing foot**, selecione Right foot ou Left foot (quando há embreagem). O direito oferece Accelerator e Brake; o esquerdo oferece apenas Clutch. O pé direito permanece no pedal selecionado durante a edição, mesmo solto. Ao fechar, volta a transferência normal entre acelerador e freio. A aba **Debug** informa se há uma configuração pessoal dos pés para os pedais equipados, em um cartão junto ao status do volante. Feet não exibe mensagens sobre configuração automática.

O componente Feet permanece montado e com os dados atualizados entre abas. Sair descarta a sessão de preview, preservando a seleção e o estado carregado; voltar não mostra uma mensagem provisória de veículo ausente. A mensagem de entrar no veículo só aparece após uma resposta real do backend. Os nomes das abas são Body, Hands, Feet e Debug.

Validação desta revisão: `Source/experiments/fullbody-test-20261014-114449`. O teste no BeamNG passou por trocas repetidas de aba mantendo o mesmo grid, ausência da mensagem provisória, status geral dos pés em Debug, edição independente do esquerdo/direito, Save/Cancel/Reset e pose nativa após reset, com um único personagem e sem novos imports. Os testes locais cobrem 411 destinos de pedais e 120 ajustes de posição/rotação, com quadril fixo, contato exato na ponta e deslocamento do joelho restrito à lateral e ao limite de 6 cm.

Os offsets ficam no referencial do contato do pedal: X lateral, Y ao longo da superfície e Z normal/profundidade, em metros; rotações XYZ em graus. A orientação é `Rz * Ry * Rx`. A rotação ocorre em torno do contato na ponta da bota, mantendo-o no lugar. Posição e rotação continuam acompanhando o prop equipado durante todo o curso e após reset; editar não reconstrói a malha nem grava arquivos por frame.

O grid apresenta esses offsets nos eixos da cabine, iguais nos dois pés: horizontal para esquerda/direita, vertical para cima/baixo e profundidade para frente/trás. A rotação usa os mesmos eixos do editor Body/Hands. O runtime fornece a orientação do contato em relação à cabine; a interface converte posição e rotação de ida e volta, sem trocar os valores ou alterar a pose de configurações antigas. A orientação fica congelada durante a sessão de edição, inclusive se a descoberta automática terminar depois. Pedais com malhas invertidas, giradas ou inclinadas não exigem controles especiais por lado.

A transferência acelerador/freio dura 0,24 s e usa `smootherstep` (ease-in-out, velocidade e aceleração nulas nas extremidades). Uma inversão começa da posição atual, sem saltar para outro pedal. Selecionar um pedal no editor e retornar à condução usam a mesma transição. Os offsets de edição interpolam em 0,12 s, no referencial local do prop; não há filtragem da posição do personagem no mundo nem atraso ao acompanhar o movimento real do pedal. A suavização do editor usa tempo real para funcionar no menu de pausa. Na condução, a transferência segue o tempo da simulação/replay; pausa mantém a fase, e um salto no replay reinicializa a pose.

`test_foot_controls.py` verifica os controles reais do Vue (setas, arraste e profundidade/twist) em seis orientações, incluindo inversão, troca de eixos e inclinação, com um oráculo independente de matrizes. Também verifica a preservação de poses antigas e singularidades de Euler. Os testes dos pedais cobrem a curva de transferência, inversão rápida, pausa/seek no replay, edição pausada e acompanhamento exato do prop durante a interpolação.

Validação no BeamNG desta revisão: `Source/experiments/fullbody-test-20261014-122743`. Scintilla e Camaro passaram pela edição dos dois pés, save/cancel/reset e pose nativa. O teste confirmou que posição e orientação atingem o destino solicitado mesmo no menu de pausa, com um único modelo e sem recriação durante a edição. As configurações pessoais são restauradas ao final do teste.

**Save** salva os pedais modificados. **Cancel** e sair da aba descartam o preview. **Reset this pedal** zera apenas o pedal selecionado e restaura seu contato automático; Save confirma esse reset. Trocar veículo/peça ou sair do carro invalida a sessão; respostas antigas não alteram a próxima sessão.

Uma superfície não reconhecida ainda aparece no seletor se o veículo fornecer um prop animado de pedal. Seu ponto inicial é o pivot real, voltado para o motorista: use o grid para colocar a ponta na superfície e ajuste a rotação. Ao salvar, o contato de referência também é salvo, permitindo animar esse pedal mesmo sem reconhecimento da geometria. O editor não cria animação para veículos que não têm props de pedais.

O arquivo pessoal `settings/hotw/pedals.json` recebe uma seção `poses`, com chave `<vehicleDirectory>::<mesh>::<signal>`. Cada registro contém `position`, `rotation` e `contact` (a superfície de referência no prop). Isso separa modelos, peças e funções, inclusive versões LHD/RHD. O salvamento preserva a seção legada `pedals`, calibrações de outros carros e metadados existentes. A build não inclui o arquivo pessoal.

## Validação manual antes do release

1. Em um veículo manual, olhe para os pés ao acelerar, frear e pressionar/soltar a embreagem. Confira contato e orientação da sola no início e fim do curso.

2. Pressione acelerador e freio juntos: apenas o pé direito deve assumir o freio. Solte o freio e confira a volta suave ao acelerador, com a sola alinhada à superfície de cada pedal.

3. Em um automático e no Citybus, confirme que o pé esquerdo permanece em repouso e não procura uma embreagem inexistente.

4. Compare pedais suspensos, pedais de piso e o pedalbox de corrida da Scintilla. Inclua Hopper e H-Series, que têm malhas compiladas.

5. Afaste/rotacione o corpo em Body, inclusive além do alcance original: pés permanecem nos pedais e mãos permanecem no volante. O joelho responde apenas lateralmente e dentro do limite, sem trocar a dobra sentada por outra postura. Abaixo dele a malha pode se estender quando necessário. Cancel/Reset restauram a calibração.

6. Teste reset do carro, troca de peças/transmissão, impactos e saída/reentrada. Não deve haver recriação do modelo por frame nem colisão com o personagem.

7. Grave um replay com acelerador, freio e embreagem. Confira reprodução, pausa, mudança de velocidade e saltos na timeline com o debug ativo.

Em 13/10/2026, os testes locais verificaram 411 poses de pedais, o descanso lateral sem embreagem, props personalizados, descoberta assíncrona, prioridade do freio, retorno ao acelerador e reutilização do cache. As medidas XML e Cached Collada foram comparadas a um leitor independente, incluindo pedais LHD/RHD do Land Cruiser.

O teste nativo `Run-FullBodyValidation.ps1 -ModsOnly` passou no Toyota Land Cruiser 300 (`lc300ken`) e BMW G20 (`G20_Domestic`): contato e orientação das botas, acelerador, freio, retorno, mãos no volante e reset sem recriar o personagem. Evidência: `Source/experiments/fullbody-test-20261013-164618`. Outros veículos devem continuar sendo conferidos visualmente antes do release; esta validação não equivale a testar todos os mods existentes.

O teste nativo `Run-FullBodyValidation.ps1 -FeetOnly` passou com a interface real no BeamNG 0.39: seleção, movimento, rotação, Save/reabertura, Reset por pedal, Cancel e saída da aba. No Camaro manual, a superfície automática da embreagem foi omitida apenas pelo teste; a calibração manual acompanhou o prop animado, foi salva/recarregada e sobreviveu ao reset. Os ossos nativos mantiveram contato/orientação dentro de 2 mm, mãos no volante e um único personagem, sem novos imports. Evidência: `Source/experiments/fullbody-test-20261013-212646`. Testes locais adicionais cobrem 120 rotações/offsets arbitrários, falha de salvamento com recuperação, sessões antigas e transforms inválidos.

Em 14/10/2026, a interface com seleção separada de pé/pedal e status em Debug passou no jogo, inclusive o seletor Left foot com apenas Clutch e edição independente do pé direito. Evidência: `Source/experiments/fullbody-test-20261014-013840`. A pedido do usuário, o experimento de giro pelo calcanhar e adaptação do joelho foi retirado; os cinco arquivos de pose/contatos/renderer foram comparados com a build anterior e restaurados integralmente. Permaneceram apenas os ajustes da interface.
