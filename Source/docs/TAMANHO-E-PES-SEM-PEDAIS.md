# Tamanho e pés sem pedais — 0.4.0 beta

Setup nas abas Body, Hands e Feet tem um controle de tamanho entre 50% e 150%, com 100% como padrão. O slider prepara o valor; Apply salva e aplica. Tamanho e postura dos cotovelos funcionam sem abrir o modo de edição. Apenas o grid e os controles de posicionamento dependem desse modo.

As três escalas são independentes: Body muda o corpo; Hands muda as duas mãos; Feet muda os dois pés. Body não multiplica o tamanho das mãos ou dos pés. O IK mantém os contatos ajustados no volante, na alavanca e nos pedais. Ombros/quadris e membros acompanham o corpo. A máscara de motion blur acompanha os novos limites.

A escala é aplicada aos vértices e às posições de bind, mantendo as matrizes de bind rígidas. Cada Apply recria apenas o ator privado do HOTW uma vez. Arrastar o slider e dirigir não recriam a malha.

Os arquivos existentes recebem um mapa opcional `scales`: body.json e feet.json usam o modelo do veículo; hands.json usa o volante. Os ajustes de posição e rotação permanecem nos campos anteriores. Sem escala salva, o padrão é 100%.

Sem embreagem detectada, o pé esquerdo pode ser ajustado em Resting position. Sem acelerador nem freio detectados, essa opção também aparece para o direito. Os ajustes ficam em feet.json, em `poses`, nas chaves `rest:/vehicles/MODELO/:L` e `rest:/vehicles/MODELO/:R`. Os pedais reais continuam usando suas chaves por malha/pedal.

`test_sizes.py` verifica as nove malhas em 50%, 69% e 150%, proporções locais independentes, contatos, matrizes e salvamentos. `test_wheel_settings.py` cobre postura sem edição e Cancel/Save com uma edição ativa. O teste nativo `--sizes` verifica o Senna, os controles reais e os pés sem pedais no jogo.
