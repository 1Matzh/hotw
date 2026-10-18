# Ícones próprios do HOTW

`Source/mod/ui/ui-vue/mods/hotw/HotwIcon.vue` reúne desenhos vetoriais originais, embutidos no componente. Não usa fontes ou nomes de ícones do jogo. A interface continua usando os controles nativos para navegação e interação.

Uso: `<HotwIcon name="pedal" />`. Em `SettingRow`, usar `icon="pedal"`.

Catálogo: `body`, `hand`, `feet`, `character`, `head`, `arm`, `wheel`, `pedal`, `edit`, `move`, `rotate`, `fine`, `elbow-width`, `elbow-bend`, `eye`, `skeleton`, `target`, `debug`, `code`, `reset`, `close`, `check`, `chevron-left`, `chevron-right`.

Para adicionar um ícone, incluir seus caminhos SVG em `paths`, em uma grade de 24 × 24. Manter traço de 1,7, pontas e junções arredondadas, sem preenchimento e com espaço para o traço nas bordas. A cor vem de `currentColor`; dimensões podem ser ajustadas por CSS com `.hotw-icon`. Não inserir texto ou bitmaps no desenho.

`HotwSelect.vue` mantém seleção, teclado e navegação do `BngSelect`, substituindo os dois slots de seta pelos SVGs HOTW. Os botões de ação também recebem SVG no conteúdo. Rótulos visíveis e nomes acessíveis ficam nos controles; os SVGs são decorativos (`aria-hidden`), sem receber foco.

Nos botões dentro de `.hotw-panel`, usar alinhamento central no eixo vertical e intervalo de `.4em` entre ícone e texto. SVGs diretamente no botão têm tamanho de `1em` e `align-self: center`, evitando herdar o alinhamento de texto dos controles nativos.

O ícone do item HOTW no menu de mods do jogo permanece registrado pela API nativa desse menu. O conteúdo do painel usa exclusivamente o catálogo acima.

`game_icons_ui.js` é instrumentação de desenvolvimento, fora do pacote distribuído. Compila os componentes no BeamNG, confere os SVGs e testa a seta de seleção.
