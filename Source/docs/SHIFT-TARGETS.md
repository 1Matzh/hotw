# Targets das alavancas — 0.4.0 beta

O antigo resolvedor escolhia o nó mais alto de `_group_nodes`. Nos carros cujas
alavancas usam os grupos `[carroceria, pomo]`, essa lista inclui também o teto.
Peças como painéis e suportes também podiam participar da busca. Em props, a
posição do transform é a origem da malha, que pode ficar longe da empunhadura.

`shifterTarget.prepare` roda no hook JBeam phase 2, antes de o jogo remover
`node.group`. Ela retém somente os IDs do grupo do pomo/haste, dentro da
respectiva flexbody, em `hotwContactNodes`. Não altera nós, bindings ou peças do
veículo. O resolvedor usa esses IDs, filtra acessórios e prefere a alavanca de
marcha ao seletor separado de reduzida. Recarregamentos preservam o metadado.
Dados antigos ainda podem usar a identidade de `firstGroup`; listas grandes
misturadas à carroceria nunca são usadas como busca de contato.

Os props usam a posição do pomo no referencial local da própria malha. O
catálogo `shifterContacts.json` inclui medições offline de 44 props oficiais,
com unidade/escala de importação aplicadas. O transform nativo já contém o
pivô e a orientação, portanto esses componentes não são aplicados duas vezes.
O ponto acompanha todas as colunas/translações do transform ao mudar a marcha,
inclusive seletores na coluna. Os três pomos genéricos anteriores permanecem
com os mesmos offsets.

O catálogo contém apenas vetores e caminhos de origem. O exportador lê a
instalação do jogo em desenvolvimento; nenhuma malha oficial é redistribuída,
importada ou analisada durante a condução. A extração de CDAE comprimido requer
`zstandard` no ambiente de desenvolvimento, sem dependência nova no runtime.
Mods sem uma medição do pomo continuam editáveis a partir do prop real. Sem
alavanca física válida não existe target fictício no centro do veículo. O
Wentward DT40L original testado usa seleção por botões, não uma alavanca.

Os ajustes do jogador continuam em `hands.json`, por malha e mão. A busca não
grava calibrações automaticamente nem altera os arquivos existentes.

## Covet e calibrações de coluna

O Covet manual usa o grupo `covet_shifter_M`, sem os sufixos knob/stick/lever.
O resolvedor agora aceita também grupos de alavanca terminados em `shifter_M`,
`shifter_A` ou `shifter`, mantendo a exclusão dos grupos de base/carroceria.
As versões manual e automática foram verificadas no jogo.

LeGran, Moonhawk, Burnside e Grand Marshal já encontravam o prop correto e o
contato sem ajuste coincidia com sua empunhadura. A comparação nativa com as
calibrações do autor reproduziu o ponto no painel: seus offsets adicionais
tinham entre 20 e 27 cm no eixo horizontal. Para esses quatro contatos,
somente `position` foi zerado; `rotation` e `gripRotation` foram preservados.
O snapshot original está em `experiments/author-calibration-snapshot-20261022`.
A instalação dessa correção deve guardar uma cópia do arquivo original antes
de atualizar as mesmas quatro posições pessoais; não é uma migração global
executada nos jogadores nem uma nova heurística durante a condução.

`handsDefaults.json` agora organiza `wheels` e `shifters` no mesmo documento,
com poses de alavanca separadas por mão. O loader continua aceitando os antigos
padrões de volante planos. Poses pessoais válidas têm prioridade sobre as
incluídas; abrir/trocar de carro não grava padrões no arquivo do jogador.
O Debug distingue `Included`, `Saved` e `Not configured` para a alavanca.
O exportador valida e combina cada mão sem apagar o ajuste da outra.

A importação inclui todas as calibrações pessoais disponíveis: 11 corpos,
17 volantes, 39 alavancas e 15 pedais. Com os padrões anteriores preservados,
o pacote contém 15 corpos, 41 volantes, 39 alavancas e 20 pedais calibrados.
A pose base compartilhada dos pés não mudou. Preferências de aparência e
interface não fazem parte da importação.

# Aviso de Imposter script

Os scripts `_native.cs` tinham o mesmo nome-base do `_native.cdae`, fazendo o
loader do jogo tentar convertê-los como scripts antigos de imposters. As
operações de sequência do HOTW tornam esse caminho incompatível, gerando o
aviso mesmo com uma malha válida. Os scripts `_actor.cs` agora carregam o ator
antes de registrar seu `TSShapeConstructor`. As operações de pose/edição são
aplicadas ao recurso carregado, sem esse sidecar. A limpeza ainda reconhece os
sidecars antigos, restrita aos arquivos privados do HOTW.

# Validação em 22/10/2026

Baseline: `Source/experiments/hand-anchor-0.4.0-shifter-baseline-20261022-172756`.
O relatório reproduz os nós de teto/carroceria no ETK I-Series, BX, Miramar e
Pessima, o painel no Sunburst e o suporte no Rockbasher. Os transforms dos props
sem offsets também reproduzem as posições incorretas dos seletores automáticos.

`hand-anchor-0.4.0-shifter-targets-fixed-20261022-174955` passou com 21 configurações:
ETK I, Roamer, Wentward, Aurata, SBR4, Sunburst, BX nas duas direções de volante,
Miramar, Pessima antiga, Rockbasher, D-Series, H-Series, Bolide e ETK K-Series.
O teste verifica IDs dos grupos reais do pomo, ausência de target inventado no
Wentward, offsets dos props, contato da palma, transform nativo do personagem e
salvar/cancelar pela interface real. A revisão visual identificou que a medição
do Miramar na coluna ainda usava seu colar de fixação, corrigida para a ponta
livre da haste; o colar pode ser mais grosso que a empunhadura.

`hand-anchor-0.4.0-column-grips-final-20261022-175955` passou com a medição final
em seis configurações: Roamer, Miramar na coluna RHD/LHD, Aurata, Rockbasher e
D-Series. As capturas confirmam o contato na ponta da alavanca de coluna. O
seletor do Aurata é distinto da alavanca alta do freio de mão. O teste de UI
também passou, preservando os perfis do volante e calibrando a alavanca por mão.
Nenhum dos dois testes corrigidos registrou `Imposter script is complex and not
supported`. Os arquivos do jogador foram restaurados exatamente pelo harness.

`hand-anchor-0.4.0-columns-covet-author-defaults-20261022-220730` comparou 11
casos, incluindo os quatro seletores com e sem os offsets salvos, e verificou
que os padrões de alavanca carregam sem configurações pessoais. A comparação
visual reproduziu o ponto no painel do Moonhawk com o offset anterior.
`hand-anchor-0.4.0-column-calibrations-corrected-20261022-221516` passou nos
quatro seletores com somente a posição corrigida, Covet manual/automático e
Roamer. As sete poses mantiveram contato da palma dentro de 0,1 mm e o ator
nativo dentro de 2 mm; a interface real também passou. Sem o aviso de imposter.
Após a restauração do harness, a instalação guardou o `hands.json` original em
`settings/hotw/migration-backup/hands-column-contacts-20261022.json` e aplicou
apenas as quatro posições corrigidas no arquivo pessoal.
