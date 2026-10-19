# Full body — beta 0.2.0

Implementação da beta 0.2.0. O pacote publicado da beta 0.1.0 permanece preservado para referência e rollback.

As regras de apresentação e o processo para preparar novos personagens estão no [padrão de personagens e visibilidade](CHARACTERS-E-VISIBILIDADE.md), incluindo classificação das partes, fechamento do pescoço e validação por câmera.

## Personagem contínuo

Um único `StaticShape` contém a geometria completa e os 55 ossos originais. As divisões por material e visibilidade mantêm os triângulos de ligação entre mangas e tronco. Não há um segundo objeto de braços nem física ou colisão própria.

`fullBodyRig.lua` amostra continuamente a animação calibrada da beta 0.1.0. Corpo e ombros permanecem na pose sentada; palmas, dedos e orientação dos pulsos recebem a transformação completa do volante, incluindo translação e inclinação após uma colisão. Os cotovelos são resolvidos entre esses pontos. Se o volante ultrapassar o alcance normal, os segmentos se estendem para preservar a ligação das mangas e o contato das mãos.

O motor controla a deformação da malha. Lua calcula transforms dos ossos; não faz skinning ou upload de vértices. A escala constante da raiz é incorporada às translações e inverse binds, preservando a deformação original, porque o setter nativo de ossos aceita somente posição e rotação.

**Elbow width** desloca os cotovelos lateralmente no referencial do motorista sentado. O menu indica porcentagens inteiras de −25% a 25%, mantendo internamente o campo em metros (−0,25 a +0,25 por cotovelo), para preservar calibrações anteriores. Valores positivos abrem os braços; negativos os aproximam do tronco. Ombros, pulsos e dedos mantêm suas posições. As mangas contínuas podem esticar para acomodar o ajuste, inclusive quando o volante está além do alcance original. Funciona também com Natural elbows desligado. O slider mantém um valor pendente; Apply atualiza a pose sem reconstruir o clip ou o modelo. Save fica bloqueado enquanto largura ou bend aguardam Apply; Save grava `arms.elbowWidth` por volante. Perfis antigos sem esse campo usam zero. A exportação dos padrões também preserva o campo.

## Controle nativo da pose

O acompanhamento lateral das pernas permanece próximo da pose original: o joelho recebe 20% do deslocamento lateral da ponta, limitado a 3 cm para cada lado. O pé direito usa apoio próximo do freio, fica reto nele e gira para o acelerador. Poses pessoais do editor têm prioridade sobre esse padrão automático.

O quadril fica fixo no banco. O joelho acompanha discretamente o pé, com subida máxima de 2 cm, profundidade até 2,5 cm e lateral até 3 cm da pose sentada. `leg_skin.py` prepara 354 vértices do personagem atual preservando a aparência neutra: pesos da bota são incorporados a Hill, e Foot é reaproveitado como extremo de extensão da canela. Esse extremo acompanha o tornozelo com o mesmo delta de rotação de Shin. Pesos lineares produzem extensão axial, com a torção da bota restrita ao punho final, evitando a dobra artificial no segmento longo. O esqueleto continua com 55 ossos. A pose padrão dos três pedais vem do SBR aprovado pelo usuário, adaptada aos eixos e tamanhos das superfícies, com prioridade para poses pessoais. Contatos, editor e ciclo de vida em [PES-E-PEDAIS.md](PES-E-PEDAIS.md); pesquisa e interpretação em [ERGONOMIA-DOS-PEDAIS.md](ERGONOMIA-DOS-PEDAIS.md).

No BeamNG 0.39, `TSShapeConstructor.setNodeTransform` funciona em TorqueScript, mas seu tipo `TransformF` não está disponível no binding Lua. O renderer usa um script nativo privado, criado uma vez com o modelo, para aplicar somente os ossos que mudaram. Campos escalares do objeto levam a pose ao script; não há escrita de arquivo ou importação COLLADA por frame.

Um único canal anima um nó auxiliar sem influência sobre a pele. Alternar sua posição invalida a pose da instância, fazendo o motor usar os novos transforms dos ossos. Os transforms nativos dos pulsos podem ser consultados pelo teste de integração; essa inspeção não ocorre na condução normal.

A amostragem da animação é reaproveitada enquanto direção e valores do editor permanecerem iguais. Deslocar o volante continua recalculando o contato e os cotovelos a cada atualização, sem invalidar a amostragem do clip. Alterar um slider, a direção ou a calibração invalida esse cache.

## Referência e ciclo de vida

- `seatAnchor.lua` guarda a pose inicial no referencial físico do banco do motorista, usando os nós fixos `ref/left/back` do assento quando disponíveis. Assim, acompanha cabine e banco suspensos sem mudar a calibração inicial; não usa o movimento da cabeça/câmera nem recaptura o volante a cada quadro. Sem esses dados, conserva o vínculo rígido anterior ao veículo. Aguarda o volante sair das coordenadas provisórias do root e apresentar três amostras estáveis. O filtro de root usa tolerância de 1 cm: transforms iniciais de replay podem ser ligeiramente diferentes de zero por precisão das coordenadas globais e não devem virar uma referência permanente de banco. Até existir uma referência válida, o personagem permanece oculto.
- Reset reutiliza o modelo, a calibração e a referência original do banco. Apenas os handles dos props são renovados. Não gera DAE nem importa COLLADA novamente.
- Sair/reentrar preserva a referência do veículo. Uma reconstrução dos dados JBeam invalida o vínculo antigo; referências fracas evitam reter os dados de veículos removidos.
- Cabeça, pescoço e suporte HANS ocultos em primeira pessoa. O exportador particiona os triângulos do pescoço e da sua transição por influência dos ossos Head/Nek, mantendo todas as faces, pesos e o esqueleto compartilhado; câmeras externas exibem o conjunto completo. Corpo, cabeça, braços e mãos têm visibilidade independente. Sair do veículo oculta o personagem inteiro.
- `neck_cover.py` fecha os 14 segmentos da abertura com uma superfície de 14 triângulos do próprio personagem, visível somente na câmera do motorista. As posições e os pesos esqueléticos da borda são iguais aos do torso. O fechamento reutiliza o material do macacão; em câmeras externas fica oculto e a geometria original do pescoço reaparece.
- O editor modifica o mesmo personagem. O debug recebe a pose contínua do renderer e a mesma transformação do corpo, sem arredondar a direção para o quadro mais próximo.
- O modelo temporário é privado ao mod. Descarregar a missão remove objeto, datablock e constructor; a criação seguinte limpa arquivos temporários anteriores desse renderer.

## Empacotamento e validação

`Source/package-files.txt` permite somente os arquivos de runtime. O preview não contém automação; o pacote de integração exige um pedido local descartável e restaura configurações/pacote normal ao finalizar.

Testes locais verificam 128 combinações de translação/inclinação/direção e 300 casos de largura dos cotovelos, ombros fixos, palmas e dedos originais, interpolação contínua, editor, inverse binds e preservação da deformação após normalizar a escala. Também cobrem referência do banco, ciclo de vida, perfis antigos, Save/Cancel/Reset e a animação da beta.

Teste nativo: Scintilla, Bastion e Citybus; deslocamento e rotação controlados da coluna; direção; reset sem recriação; visibilidade; sair/reentrar; velocidade, frenagem e impacto; editor. Compara posição e orientação dos pulsos nativos com a pose calculada e os transforms reais do personagem com a cabine. No ônibus, valida +15 cm e −10 cm diretamente nos ossos nativos dos cotovelos, sem mudar mãos ou reconstruir o modelo/clip, e confirma +15 cm após salvar e fechar o editor. A fixture Vue valida edição, slider independente de Natural elbows, persistência, cancelamento e rótulo v0.2.0 beta. Evidências e tempos medidos com `hptimer()` ficam em `Source/experiments/fullbody-test-*`.

Na validação final de 12/10/2026, o renderer mediu médias de 0,90 ms em repouso, 0,93 ms em movimento e 1,02 ms durante direção, com percentis 95 entre 1,98 e 2,31 ms. O editor mediu 1,75 ms de média e 1,87 ms no percentil 95, incluindo um pico de aproximadamente 508 ms ao trocar/carregar os dados de calibração. Esse carregamento do editor é distinto do reset, que manteve uma única criação do modelo durante todo o teste. São tempos deste computador/cenário, sem comparação de FPS com a beta.

## Limites

Motion blur mantém o comportamento e o aviso da beta. Os pés acompanham os pedais com resposta discreta das pernas e deformação gradual da calça; a animação de câmbio ainda não foi implementada. A pose sentada depende da configuração do volante e pode precisar de ajuste por veículo. Colisões extremas ou larguras exageradas podem esticar a roupa ou atravessar elementos da cabine; preservar contato tem prioridade. A medição do renderer não substitui um benchmark comparativo de FPS.
