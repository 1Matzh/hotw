# Pés e pedais

## Fluxo atual da 0.3.0 — referências diretas e edição manual

A seleção usa a função do prop animado (`throttle`, `brake`, `clutch` e seus aliases), sem exigir nomes de malha contendo "pedal". A origem/transformação nativa é o target inicial quando não existe um contato conhecido. Não há leitura/importação de DAE/CDAE, fila de descoberta ou gravação automática no carregamento. Um prop nativo que ainda não está disponível é aguardado sem repetir consultas de configuração a cada frame.

Contatos oficiais incluídos, overrides legados e calibrações manuais continuam funcionando. Nos demais pedais, o ponto inicial pode precisar de ajuste porque a origem do modelo não é necessariamente sua superfície. O editor move a ponta e a orientação do pé no referencial do prop; o offset salvo acompanha sua transformação real durante todo o curso.

Somente Save confirma as alterações em `settings/hotw/pedals.json`, na seção `poses`, com chave veículo/malha/função. Abrir o editor, carregar um carro, trocar personagem, dirigir, fazer preview e Cancel não gravam configurações de pedais. Campos extras de builds anteriores são preservados pelo salvamento manual, sem migração ou exclusão automática. A experiência depende de o veículo fornecer props animados válidos; um pedal inexistente ou imóvel não ganha animação pelo mod.

A pose base e as regras de transferência já aprovadas permanecem as mesmas. Em Body → Animation, Leg extension permite liberar a extensão para bancos reclinados e pedais distantes. O padrão é 0%, preservando a postura anterior; 100% usa toda a extensão adaptativa descrita abaixo. As seções abaixo documentam sua implementação e o histórico das alternativas anteriores.

O personagem continua sendo um único StaticShape, com a malha e os 55 ossos originais. O quadril fica no banco; perto da pose base, o joelho acompanha discretamente o pedal. Com a extensão opcional em 100%, a coxa e a canela se alinham gradualmente para alcançar contatos mais distantes, mantendo pelo menos 12° de dobra no joelho. A ponta e a orientação do pé continuam exatamente no alvo. A canela usa deformação axial linear; a torção da bota fica restrita à faixa final do punho da calça. A pose neutra foi preservada; não há ossos novos, remapeamento por frame ou upload de vértices. Pesquisa e critérios em [ERGONOMIA-DOS-PEDAIS.md](ERGONOMIA-DOS-PEDAIS.md).

## Comportamento

- O pé esquerdo acompanha a embreagem equipada, inclusive quando ela está solta. Sem embreagem, descansa 12 cm mais à esquerda no referencial da cabine, preservando a orientação original da bota; não assume o freio. Uma embreagem sem prop nativo disponível mantém o repouso até sua referência ficar pronta.

- O pé direito fica no acelerador por padrão. O freio tem prioridade quando acionado, inclusive se ambos estiverem pressionados. Histerese de 3% para começar e 1% para terminar evita oscilações perto do zero.

- A pose padrão vem dos três pedais do SBR ajustados e aprovados pelo usuário, armazenada no ZIP em `hotw/feetDefaults.json`. Posição e orientação foram convertidas para o referencial canônico da superfície. Os offsets laterais/longitudinais escalam pela largura/comprimento da face; profundidade permanece em metros. Assim os mesmos ajustes se adaptam a pedais com tamanhos e eixos diferentes. Contatos legados sem dimensões usam escala pela raiz da razão de áreas, ou escala unitária se a área também estiver ausente.

- A transferência acelerador/freio dura 0,24 s com ease-in-out e acompanha os props equipados. A referência de giro pelo apoio anterior permanece como fallback se o arquivo de padrões estiver ausente/inválido. A pose aprovada do SBR tem prioridade sobre esses antigos limites de giro automáticos.

- As calibrações pessoais existentes continuam definindo uma pose absoluta por pedal. Abrir o editor sem calibração usa a pose automática atual como referência, sem mudar a posição/orientação do pé. Reset this pedal restaura essa referência automática; o jogador pode escolher uma pose diferente e salvá-la normalmente. Cancel devolve o comportamento automático quando não há configuração salva.

- Posição e orientação vêm de `getLiveTransformWorld()` do prop realmente equipado; `getDataValue()` decide a transferência. Não há eventos de input simulados, consulta assíncrona à física ou alteração dos pedais.

- Replay usa o tempo da gravação para a transferência. Pausa mantém a pose; saltos de tempo ou troca de replay colocam o pé no destino atual, sem terminar uma transferência de outro trecho.

- Reset descarta os vínculos dos pedais, mas reaproveita o personagem carregado. O debug e a malha usam a mesma pose; Targets/Values incluem os contatos dos pés.

- Nos contatos próximos, o joelho mantém os limites anteriores: subida de até 2 cm, profundidade de até 2,5 cm e lateral de até 3 cm. Com a extensão opcional ativa, quando a distância quadril–tornozelo ultrapassa a distância de repouso mais 4% do comprimento da perna, esses limites cedem gradualmente a um IK de dois segmentos. A extensão usa uma transição suave e dobra mínima de 12°, sem travar a perna reta. Além do alcance físico, os dois segmentos se estendem proporcionalmente para preservar o contato. O mesmo vale para um pé de descanso ajustado manualmente. Comprimentos e limites são calculados ao preparar o rig, respeitando a escala do corpo.

Validação local desta correção: 6.696 poses de extensão nos nove personagens, com corpo em 50%, 100% e 150%, incluindo pedais elevados/laterais e alvos além do alcance. Os testes verificam continuidade, dobra mínima, proporção dos segmentos e preservação dos pés, quadril e mãos. Também passaram os 411 destinos de pedais, controles de transferência e 60 poses de deformação da canela, com a extensão desligada e ligada, mantendo os punhos da calça a menos de 0,3 mm das botas. Não foi feita nova validação visual no jogo nesta revisão.

## Contatos e personagens

A referência lateral do joelho recebe 20% do deslocamento da ponta, limitada a 3 cm da pose original, inclusive no descanso sem embreagem. Esses limites são ajustes visuais desto personagem, não limites anatômicos universais. `feet.json` registra ponta e calcanhar. `leg_skin.py` deixa a bota rigidamente ligada ao osso Hill e reaproveita o nó Foot existente como extremo de extensão da canela. Esse extremo acompanha a posição do tornozelo com o mesmo delta de rotação da canela; pesos lineares produzem extensão axial. Só a faixa final de 94%–98% do comprimento passa à orientação da bota. O debug mostra o extremo físico da bota, em vez de apresentar esse nó de controle como ponta do pé.

A referência original está em `Source/assets/foot_reference/sbr-pedals.json`. `Source/tools/export_foot_defaults.py` regenera os padrões a partir dela, sem ler ou alterar as configurações pessoais. `test_foot_defaults.py` verifica reprodução exata dos três ajustes aprovados, 120 referenciamentos/tamanhos diferentes, aplicação no runtime e prioridade de uma pose pessoal.

`hotw/pedalContacts.json` contém 137 superfícies oficiais medidas em metros locais, incluindo largura e comprimento, sem adicionar o pivot novamente. O runtime transforma os contatos pelo prop a cada frame; não lê geometrias nem grava arquivos nessa etapa. Hastes, braços auxiliares e freio de estacionamento não são escolhidos como apoio. Quando existem pads separados, eles têm prioridade. A descoberta de superfícies de mods também registra largura/comprimento para adaptar a pose padrão.

Pedais desconhecidos são identificados pelos props de `throttle`, `brake` e `clutch`, incluindo os aliases `*_input`. `pedalGeometry.lua` mede as faces da malha equipada, sem depender de uma lista de marcas ou de nomes específicos de mods. Malhas XML e Cached Collada são suportadas, inclusive arquivos binários com extensão `.dae`. Para Cached Collada comprimido, o próprio motor extrai os pedais para uma malha temporária pequena; os objetos de leitura não têm colisão, ficam fora da cena visível e são apagados depois. As malhas do veículo e o rig do personagem permanecem intactos.

A descoberta ocorre em `onUpdate`, um arquivo por atualização, fora do renderizador do personagem. O resultado fica em memória por diretório e malha durante a sessão. Reset e troca de configuração reutilizam os contatos encontrados; novos pedais recebem uma nova descoberta. Enquanto ela termina, os pés mantêm o repouso da cabine. Os contatos oficiais e as configurações pessoais existentes têm prioridade. Não há dependência externa de descompressão na build.

`hotw/rigged/feet.json` contém o ponto de contato da ponta da sola, direção dos dedos e normal superior de cada bota, relativos ao osso `RIG_Hill`. A normal vem da maior superfície inferior e o contato é medido na faixa final de 8 mm da sola. Quando a ponta pertence a uma seção curva separada, mais de 3 cm à frente da superfície plana principal, a medição inclui as faces inferiores dessa seção. Isso corrige a bota esquerda, cuja ponta real ficava cerca de 9 cm além do contato anterior. O contato direito já correto é preservado. Ambos os pés usam o mesmo solver e ajustes de posição/rotação em torno da ponta. Novas personagens devem regenerar esses dados juntamente com o padrão de visibilidade descrito em [CHARACTERS-E-VISIBILIDADE.md](CHARACTERS-E-VISIBILIDADE.md).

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

Validação da revisão anterior, ainda com joelhos limitados à lateral: `Source/experiments/fullbody-test-20261014-114449`. O teste no BeamNG passou por trocas repetidas de aba mantendo o mesmo grid, ausência da mensagem provisória, status geral dos pés em Debug, edição independente do esquerdo/direito, Save/Cancel/Reset e pose nativa após reset, com um único personagem e sem novos imports. Os testes locais cobrem 411 destinos de pedais e 120 ajustes de posição/rotação, com quadril fixo, contato exato na ponta e deslocamento do joelho restrito à lateral e ao limite de 6 cm.

Os offsets ficam no referencial do contato do pedal: X lateral, Y ao longo da superfície e Z normal/profundidade, em metros; rotações XYZ em graus. A orientação é `Rz * Ry * Rx`. A rotação ocorre em torno do contato na ponta da bota, mantendo-o no lugar. Posição e rotação continuam acompanhando o prop equipado durante todo o curso e após reset; editar não reconstrói a malha nem grava arquivos por frame.

O grid apresenta esses offsets nos eixos da cabine, iguais nos dois pés: horizontal para esquerda/direita, vertical para cima/baixo e profundidade para frente/trás. A rotação usa os mesmos eixos do editor Body/Hands. O runtime fornece a orientação do contato em relação à cabine; a interface converte posição e rotação de ida e volta, sem trocar os valores ou alterar a pose de configurações antigas. A orientação fica congelada durante a sessão de edição, inclusive se a descoberta automática terminar depois. Pedais com malhas invertidas, giradas ou inclinadas não exigem controles especiais por lado.

A transferência acelerador/freio dura 0,24 s e usa `smootherstep` (ease-in-out, velocidade e aceleração nulas nas extremidades). Uma inversão começa da posição atual, sem saltar para outro pedal. Selecionar um pedal no editor e retornar à condução usam a mesma transição. Os offsets de edição interpolam em 0,12 s, no referencial local do prop; não há filtragem da posição do personagem no mundo nem atraso ao acompanhar o movimento real do pedal. A suavização do editor usa tempo real para funcionar no menu de pausa. Na condução, a transferência segue o tempo da simulação/replay; pausa mantém a fase, e um salto no replay reinicializa a pose.

`test_foot_controls.py` verifica os controles reais do Vue (setas, arraste e profundidade/twist) em seis orientações, incluindo inversão, troca de eixos e inclinação, com um oráculo independente de matrizes. Também verifica a preservação de poses antigas e singularidades de Euler. Os testes dos pedais cobrem a curva de transferência, inversão rápida, pausa/seek no replay, edição pausada e acompanhamento exato do prop durante a interpolação.

Validação no BeamNG desta revisão: `Source/experiments/fullbody-test-20261014-122743`. Scintilla e Camaro passaram pela edição dos dois pés, save/cancel/reset e pose nativa. O teste confirmou que posição e orientação atingem o destino solicitado mesmo no menu de pausa, com um único modelo e sem recriação durante a edição. As configurações pessoais são restauradas ao final do teste.

**Save** salva os pedais modificados. **Cancel** e sair da aba descartam o preview. **Reset this pedal** zera apenas o pedal selecionado e restaura seu contato automático; Save confirma esse reset. Trocar veículo/peça ou sair do carro invalida a sessão; respostas antigas não alteram a próxima sessão.

Uma superfície não reconhecida ainda aparece no seletor se o veículo fornecer um prop animado de pedal. Seu ponto inicial é o pivot real, voltado para o motorista: use o grid para colocar a ponta na superfície e ajuste a rotação. Ao salvar, o contato de referência também é salvo, permitindo animar esse pedal mesmo sem reconhecimento da geometria. O editor não cria animação para veículos que não têm props de pedais.

O arquivo pessoal `settings/hotw/pedals.json` recebe uma seção `poses`, com chave `<vehicleDirectory>::<mesh>::<signal>`. Cada registro contém `position`, `rotation` e `contact` (a superfície de referência no prop). Isso separa modelos, peças e funções, inclusive versões LHD/RHD. O salvamento preserva a seção legada `pedals`, calibrações de outros carros e metadados existentes. A build não inclui o arquivo pessoal.

## Validação manual antes do release

A revisão `Source/experiments/fullbody-test-20261014-183432` passou com o SBR manual: acelerador, freio, embreagem solta/pressionada, retorno e reset; depois validou acelerador/freio do ETK-C usando os padrões incluídos. Foram sete checkpoints do pé direito e dois da embreagem. Os transforms nativos dos pés, joelhos e extremos de extensão coincidiram com a pose, com um único modelo. A simulação foi retomada explicitamente no teste e as assistências foram desativadas apenas na sessão isolada; configurações e pacote foram restaurados ao final. O arquivo pessoal dos pedais manteve exatamente o mesmo SHA-256. A primeira tentativa não mediu os inputs porque a interface estava pausada; não foi tratada como validação da animação. Os testes locais adicionais confirmam as três poses aprovadas, transferência entre 120 bases/tamanhos, prioridade pessoal e correspondência dos vértices da canela à extensão axial linear em 18 poses, sem a curvatura artificial da revisão anterior.

A revisão `Source/experiments/fullbody-test-20261014-161227` validou a versão anterior com comprimentos rígidos. A revisão atual `Source/experiments/fullbody-test-20261014-165047` passou no BeamNG com SBR e ETK-C: aceleração, freio, retorno, reset, ossos nativos, ponta em contato, altura limitada a 2 cm, profundidade/lateral limitadas e um único personagem sem reconstrução no reset. Não foram capturadas screenshots; a avaliação visual fica com o usuário. Os testes locais cobrem 411 destinos, 120 ajustes arbitrários e 549 etapas de transferência. `test_leg_skin.py` verifica 1.399 vértices neutros preservados, punhos da calça até 0,3 mm do movimento das botas em 18 poses de compressão/extensão/torção e contatos de ponta/calcanhar regenerados sem mudança. Editor, controles, pescoço fechado, animação das mãos e inverse binds também passaram.

1. Em um veículo manual, olhe para os pés ao acelerar, frear e pressionar/soltar a embreagem. Confira contato e orientação da sola no início e fim do curso.

2. Pressione acelerador e freio juntos: apenas o pé direito deve assumir o freio. Solte o freio e confira a volta suave ao acelerador. Sem calibração pessoal, o pé deve ficar reto no freio e diagonal no acelerador, com a ponta no pedal e o calcanhar próximo do apoio atrás do freio. Confira também o acompanhamento lateral discreto do joelho e o encaixe da calça na bota.

3. Em um automático e no Citybus, confirme que o pé esquerdo permanece em repouso e não procura uma embreagem inexistente.

4. Compare pedais suspensos, pedais de piso e o pedalbox de corrida da Scintilla. Inclua Hopper e H-Series, que têm malhas compiladas.

5. Afaste/rotacione o corpo em Body: pés permanecem nos pedais e mãos no volante. Aproxime o pé no editor Feet e confira que o joelho permanece perto da pose base e a calça acompanha a bota, inclusive com giro. A subida não deve passar de 2 cm. Cancel/Reset restauram a calibração.

6. Teste reset do carro, troca de peças/transmissão, impactos e saída/reentrada. Não deve haver recriação do modelo por frame nem colisão com o personagem.

7. Grave um replay com acelerador, freio e embreagem. Confira reprodução, pausa, mudança de velocidade e saltos na timeline com o debug ativo.

Em 13/10/2026, os testes locais verificaram 411 poses de pedais, o descanso lateral sem embreagem, props personalizados, descoberta assíncrona, prioridade do freio, retorno ao acelerador e reutilização do cache. As medidas XML e Cached Collada foram comparadas a um leitor independente, incluindo pedais LHD/RHD do Land Cruiser.

O teste nativo `Run-FullBodyValidation.ps1 -ModsOnly` passou no Toyota Land Cruiser 300 (`lc300ken`) e BMW G20 (`G20_Domestic`): contato e orientação das botas, acelerador, freio, retorno, mãos no volante e reset sem recriar o personagem. Evidência: `Source/experiments/fullbody-test-20261013-164618`. Outros veículos devem continuar sendo conferidos visualmente antes do release; esta validação não equivale a testar todos os mods existentes.

O teste nativo `Run-FullBodyValidation.ps1 -FeetOnly` passou com a interface real no BeamNG 0.39: seleção, movimento, rotação, Save/reabertura, Reset por pedal, Cancel e saída da aba. No Camaro manual, a superfície automática da embreagem foi omitida apenas pelo teste; a calibração manual acompanhou o prop animado, foi salva/recarregada e sobreviveu ao reset. Os ossos nativos mantiveram contato/orientação dentro de 2 mm, mãos no volante e um único personagem, sem novos imports. Evidência: `Source/experiments/fullbody-test-20261013-212646`. Testes locais adicionais cobrem 120 rotações/offsets arbitrários, falha de salvamento com recuperação, sessões antigas e transforms inválidos.

Em 14/10/2026, a interface com seleção separada de pé/pedal e status em Debug passou no jogo, inclusive o seletor Left foot com apenas Clutch e edição independente do pé direito. Evidência: `Source/experiments/fullbody-test-20261014-013840`. A pedido do usuário, o experimento de giro pelo calcanhar e adaptação do joelho foi retirado; os cinco arquivos de pose/contatos/renderer foram comparados com a build anterior e restaurados integralmente. Permaneceram apenas os ajustes da interface.


## Histórico da 0.3.0 — descoberta original com aviso

Este fluxo foi substituído pelas referências diretas descritas no início do documento.

A pedido do autor, a 0.3.0 voltou ao fluxo de descoberta dos pedais usado antes dos experimentos de ajuste opcional, como na 0.2.2. `pedalGeometry.lua` e seu acionamento por `pedalTargets.lua` foram restaurados; não há ajuste automático das mãos nem opções/botões de busca na interface. A posição e a rotação base dos pés, as superfícies oficiais, os personagens e as correções de mãos/cotovelos permanecem intactos.

Quando uma busca de superfície desconhecida começa, uma notificação informa: “Finding pedals for this vehicle. Loading may temporarily reduce FPS.” Ela é disparada antes da enumeração dos arquivos, fica aberta durante a fila e fecha ao concluir, esgotar os candidatos ou limpar o mod. Reiniciar um carro com contatos em cache não repete o aviso. A restauração não promete eliminar a queda de FPS da descoberta; sua otimização ficou para outra etapa.

As calibrações pessoais continuam no formato original por veículo, malha e função. Registros de chave compartilhada criados nas builds intermediárias também são lidos como fallback, sem migrar nem regravar arquivos automaticamente. Um registro específico do veículo tem prioridade. O arquivo de preferências do jogador não é apagado; opções experimentais antigas são ignoradas pela interface restaurada.

`test_pedal_loading_notice.py` cobre a ordem do aviso, término, busca sem resultado, limpeza e reutilização silenciosa do cache. As regressões de descoberta, editor, medidas, limpeza de temporários e pose base também foram executadas.

Validação nativa concluída: `Source/experiments/hand-anchor-0.3.0-original-pedal-discovery-20261016-234832/result.json` passou com a Silvia S15 manual. Os três contatos foram encontrados automaticamente; houve um aviso de busca e um fechamento. O reset manteve uma construção do personagem, contatos nativos corretos e nenhum novo aviso. Nenhuma calibração pessoal foi gravada. ZIP e settings anteriores foram restaurados pelo runner.


## Validação das referências diretas

`test_pedal_targets.py` e `test_pedal_editor.py` impedem o carregamento do módulo de descoberta no runtime, verificam props desconhecidos, aliases, handles que chegam depois de vdata, movimento real, edição, Save/Cancel/Reset, replay, ausência de embreagem e preservação dos dados do jogador. `test_idle_reporting.py` cobre 120 segundos sem descoberta ou gravações periódicas.

O harness `build_hand_anchor_validation.py ARQUIVO.zip --pedal-props` e `Run-HandAnchorValidation.ps1 -Variant 0.3.0-manual-pedal-props` testa Rolls-Royce Ghost LHD/RHD, Maserati Levante LHD/RHD e Silvia S15 manual. Confere o contato nativo da ponta, offsets em relação ao prop, save/reabertura/reset, descanso sem embreagem, embreagem equipada e ausência de gravação antes de Save. ZIP e settings anteriores são restaurados.
