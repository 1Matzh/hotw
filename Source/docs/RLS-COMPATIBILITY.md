# Compatibilidade com RLS

O carregador do BeamNG compartilha a mesma tabela entre
`vehicle.directoriesLoaded` e `ioCtx.preloadedDirs`. O HOTW acrescentava `/hotw/`
nessa tabela para carregar a malha de referência do volante. Como essa pasta
contém recursos gráficos, não peças JBeam pré-carregadas, o leitor nativo
`jbeam/io.getPart` falhava ao chegar nela procurando uma peça ausente ou um
slot vazio (`partName = ""`). A loja de peças do RLS expôs esse problema.

`previewRenderer.inject` agora copia a lista antes de acrescentar o caminho de
malhas. O contexto JBeam original permanece intacto, incluindo caminhos de
outros mods e sua ordem. O carregador de malhas continua recebendo `/hotw/`.
Não há substituição de funções do BeamNG ou do RLS, nem supressão de erros.

`Source/tests/test_rls_compatibility.py` reproduz a falha anterior e verifica a
correção usando o leitor JBeam da instalação local e o wrapper `hookedGetPart`
extraído do RLS 2.8.0. O teste simula os arquivos de peças e a injeção de slots;
não executa a campanha completa. Aceita `--game-root` e `--rls-archive`.

Após atualizar o pacote, reinicie o jogo para descartar contextos já alterados
pela versão anterior. Saves e configurações pessoais não são modificados.
