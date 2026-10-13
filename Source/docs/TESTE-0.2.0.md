# Hands on the Wheel — 0.2.0 beta

Autor: **1Matzh**. Pacote: `Dist/handsonthewheel-beta-0.2.0.zip`.

## Novidades

- Motorista completo em um único modelo com esqueleto compartilhado. Corpo e ombros ficam na cabine, mãos acompanham o volante e mangas permanecem contínuas mesmo quando a coluna se desloca.
- Reset reaproveita o personagem carregado e o debug usa a mesma pose da malha.
- Pés acompanham os pedais reais no mesmo modelo, preservando coxas e joelhos na postura original: esquerdo na embreagem quando equipada, direito alternando entre acelerador e freio com prioridade para o freio. Body mantém os pés ancorados mesmo ao afastar o banco. Veja [comportamento e teste manual dos pedais](PES-E-PEDAIS.md).
- Body → Setup → **Elbow width** abre ou fecha os cotovelos, com porcentagens inteiras de −25% a 25% e botão Apply, assim como Elbow bend. O slider só altera o valor pendente; Apply atualiza a pose e Save grava. Funciona com Natural elbows ligado ou desligado; ombros e mãos continuam no lugar. Larguras grandes podem esticar as mangas. A indicação percentual preserva o efeito das calibrações anteriores.
- Cabeça, pescoço e suporte HANS ocultos na câmera do motorista, evitando obstrução ao olhar para baixo. Uma superfície do macacão fecha a abertura do pescoço nessa câmera, com os mesmos pesos da borda. O personagem permanece completo nas câmeras externas.
- Largura salva por volante em `settings/hotw/wheels.json`. Perfis antigos mantêm o comportamento anterior com largura zero, e padrões do ZIP continuam respeitando as configurações pessoais.
- Versão 0.2.0 beta no menu, nos metadados e nos logs do mod.

## Teste manual

1. Abra Pausa → Mods → HOTW Settings → Body e ative Editing mode.
2. Arraste Elbow width para um valor positivo, especialmente em ônibus/caminhões, e clique em Apply. Os cotovelos devem se afastar do tronco, mantendo o contato das mãos com o volante. Valores negativos fazem o movimento contrário; zero volta à pose base.
3. Gire o volante e confira as mangas em câmera externa. Teste também com Natural elbows desligado.
4. Use Save, troque de veículo e volte ao mesmo volante para conferir persistência. Cancel deve descartar uma nova largura; Reset restaura o padrão incluído para aquele volante.
5. Confira reset do veículo, sair/reentrar e deslocamento da coluna após colisão. O corpo deve permanecer no banco, sem perder a ligação das mangas.

O motion blur mantém o aviso e a limitação já conhecidos. Pernas usam a pose sentada; animações de pedais e câmbio ficam para versões futuras.
