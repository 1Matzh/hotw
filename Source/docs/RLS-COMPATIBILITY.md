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

## Desativar todos os mods — 27/10/2026

Este é um problema distinto do contexto JBeam acima. O gerenciador nativo
`deactivateAllMods` chama `FS:unmountList` para todos os pacotes antes de
enviar `onModDeactivated` para cada um. Portanto, os arquivos do RLS já não
estão disponíveis no VFS quando chega a primeira notificação.

O RLS 2.8.0 ignora a notificação de seu próprio pacote, mas, para qualquer
outro mod, chama `refreshDeclarations` → `ownerCatalog.scan` →
`jsonReadFile('/gameplay/overhaul/ui/coreRouteOwners.json')`. Como seu ZIP já
foi desmontado, a leitura retorna nil e o assert interrompe o lote. HOTW
aparece no log por ser o primeiro item notificado, não por apagar esse JSON.
O arquivo continua presente dentro do ZIP do RLS.

`test_mod_deactivation.py` executa os corpos reais dessas funções, com VFS
simulado, e reproduz o erro tanto com HOTW quanto somente com um mod alheio.
Também verifica que o ZIP HOTW usa apenas namespaces próprios. Nenhum
arquivo do RLS, do jogo, nem estado de ativação dos outros mods é alterado.
A correção desse callback deve ser feita no RLS: o refresh precisa tolerar
que os recursos do próprio RLS estejam desmontados durante o lote.

Na auditoria das limpezas, os testes de cache verificam a preservação de
arquivos alheios em 100 trocas de rig e 100 importações de corpo. A limpeza
de texturas ganhou uma validação adicional do caminho completo: além do
nome gerado pelo HOTW, o arquivo deve estar diretamente na pasta privada
de aparência. Resultados externos, subpastas e caminhos com `..` são
rejeitados. Isso é uma proteção adicional, não a causa do erro do RLS.

O `icon.jpg` do gerenciador também foi incluído, usando a miniatura existente
do Original Driver. O 404 desse ícone era um recurso visual ausente e não
provocava a falha Lua. Não é possível servir o ícone de um pacote desmontado.

## Ativação individual pelo gerenciador

O `info.json` local agora declara `tagid: HANDSONTHEWHEEL`, correspondente
ao ID normalizado da pasta `mod_info/handsonthewheel`. Sem esse campo,
`getModNameFromID` não encontrava o pacote `hotw-0.4.1` ao receber
`activateModId('HANDSONTHEWHEEL')`, gerando `mod not existing` antes de
executar qualquer código HOTW. O campo `icon: icon.jpg` também aponta
explicitamente para o recurso incluído.

`test_mod_metadata.py` reproduz essa falha com os metadados antigos e
confere três ciclos de ativação/desativação usando as funções nativas do
gerenciador e o bootstrap HOTW, em ambiente simulado. Não inventa IDs do
repositório online, não modifica o gerenciador e não edita `mods/db.json`.
Após instalar o ZIP atualizado, reiniciar o jogo permite ao gerenciador
atualizar naturalmente os metadados do pacote.
