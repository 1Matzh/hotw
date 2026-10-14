# Hands on the Wheel — 0.2.0 beta

Autor: **1Matzh**. Pacote: `Dist/handsonthewheel-beta-0.2.0.zip`.

## Novidades

- Motorista completo em um único modelo com esqueleto compartilhado. Corpo e ombros ficam na cabine, mãos acompanham o volante e mangas permanecem contínuas mesmo quando a coluna se desloca.
- Reset reaproveita o personagem carregado e o debug usa a mesma pose da malha.
- Pés acompanham os pedais reais no mesmo modelo: esquerdo na embreagem quando equipada, direito alternando entre acelerador e freio com prioridade para o freio. Joelho acompanha levemente para os lados, preservando a dobra sentada; o contato esquerdo inclui a ponta curva da bota. Body mantém os pés ancorados mesmo ao afastar o banco. Veja [comportamento e teste manual dos pedais](PES-E-PEDAIS.md).
- Aba **Feet** para ajustar manualmente posição e rotação nos pedais equipados, com seleção de pé e pedal, preview, ajuste fino e Save/Cancel/Reset por pedal. Status de configuração pessoal fica em Debug. Funciona também em props de mods cuja superfície não é reconhecida automaticamente; calibrações pessoais ficam em `settings/hotw/pedals.json`.
- Body → Setup → **Elbow width** abre ou fecha os cotovelos, com porcentagens inteiras de −25% a 25% e botão Apply, assim como Elbow bend. O slider só altera o valor pendente; Apply atualiza a pose e Save grava. Funciona com Natural elbows ligado ou desligado; ombros e mãos continuam no lugar. Larguras grandes podem esticar as mangas. A indicação percentual preserva o efeito das calibrações anteriores.
- Cabeça, pescoço e suporte HANS ocultos na câmera do motorista, evitando obstrução ao olhar para baixo. Uma superfície do macacão fecha a abertura do pescoço nessa câmera, com os mesmos pesos da borda. O personagem permanece completo nas câmeras externas.
- Largura salva por volante em `settings/hotw/wheels.json`. Perfis antigos mantêm o comportamento anterior com largura zero, e padrões do ZIP continuam respeitando as configurações pessoais.
- Versão 0.2.0 beta no menu, nos metadados e nos logs do mod.
- Abas Body, Hands, Feet e Debug. Feet mantém os dados carregados entre abas; Debug mostra cartões padronizados para configuração do volante e dos pés como conjunto.

## Teste manual

Sem pose pessoal salva, os pés usam os três ajustes aprovados do SBR, incluídos no ZIP e adaptados à orientação e ao tamanho de cada superfície. Os joelhos ficam perto da postura original: lateral até 3 cm, profundidade até 2,5 cm e subida até 2 cm. A canela estende/comprime axialmente; a torção da bota fica restrita ao punho da calça. Configurações pessoais têm prioridade; Reset this pedal permite usar o padrão no editor. Veja [referências e procedimento](ERGONOMIA-DOS-PEDAIS.md).

1. Abra Pausa → Mods → HOTW Settings → Body e ative Editing mode.
2. Arraste Elbow width para um valor positivo, especialmente em ônibus/caminhões, e clique em Apply. Os cotovelos devem se afastar do tronco, mantendo o contato das mãos com o volante. Valores negativos fazem o movimento contrário; zero volta à pose base.
3. Gire o volante e confira as mangas em câmera externa. Teste também com Natural elbows desligado.
4. Use Save, troque de veículo e volte ao mesmo volante para conferir persistência. Cancel deve descartar uma nova largura; Reset restaura o padrão incluído para aquele volante.
5. Confira reset do veículo, sair/reentrar e deslocamento da coluna após colisão. O corpo deve permanecer no banco, sem perder a ligação das mangas.

6. Em Feet, ajuste acelerador e freio, salve e reabra. Confira Cancel, Reset this pedal, troca de aba e reset do carro. Em um manual, ajuste a embreagem; em um automático, ela não deve aparecer. Ponta da bota deve seguir o contato ao rotacionar.

O motion blur mantém o aviso e a limitação já conhecidos. Animações de câmbio ficam para versões futuras.
