# Implementação 0.1.0

## Decisão

Ler a transformação ao vivo do prop de direção no contexto GE Lua. Isso evita reconstruir seu giro usando input normalizado e dispensa mensagens por quadro entre Vehicle Lua e GE Lua neste experimento.

Referências locais inspecionadas na instalação 0.39.4.0, em `G:\SteamLibrary\steamapps\common\BeamNG.drive`:

- `lua/ge/extensions/editor/vehicleEditor/liveEditor/veLightsDebug.lua`: `getProp`, `getLiveTransformWorld`, coluna de posição somada à posição do veículo e orientação por quaternion.
- `lua/ge/extensions/core/vehicle/manager.lua`: `getVehicleData` e bundle com `vdata`.
- `lua/ge/extensions/core/camera.lua`: `getActiveCamName`.
- `lua/ge/extensions/core/modmanager.lua`: descoberta de `scripts/*/modScript.lua` e unload manual.
- `lua/common/jbeam/sections/meshs.lua`: IDs de props, ocultação do volante e unidades de rotação processadas.
- `content/vehicles/common.zip`, entrada `vehicles/common/pickup/pickup_steeringwheels.jbeam`: nomes das duas malhas originais e eixo de rotação Y. Daí a hipótese de pontos no plano XZ.

Arquivos originais foram apenas lidos; não foram copiados para o pacote. Perfis e código do protótipo foram escritos no projeto.

## Segurança operacional

Sem modificação de props, comandos de direção, nós ou física. Consulta apenas o veículo do jogador. Resolve dados novamente em cada quadro para evitar referências nativas antigas após reset. Mais de um volante compatível desativa a exibição. Erro de renderização interrompe novas tentativas e registra uma única falha, liberada por reload.

## O que o teste pode demonstrar

Marcadores acompanhando o volante validam acesso ao referencial animado. Não demonstram acesso a ossos, skinning ou execução de IK. Esses continuam como próximos experimentos.

## Testes fora do jogo

`Source/tests/test_runtime.py` executa os arquivos Lua reais usando Lupa/LuaJIT, com APIs do jogo simuladas. Verifica carregamento, transformação dos marcadores, câmera, veículo ausente, props desconhecidos/ambíguos, troca/reset, erro e recuperação. Isso não valida as assinaturas nativas nem a renderização do BeamNG.

Dependência local de desenvolvimento: `lupa`, instalada em `Source/tools/vendor` (não empacotada). Executar com Python: `python Source/tests/test_runtime.py`.

Resultado em 22/09/2026: testes passaram com Lupa 2.8/LuaJIT 2.1. ZIP validado com quatro entradas, instalado e comparado por SHA-256 com Dist. Hash da versão entregue: `50379968030C856D9F70DE1446BE6DFF548D46BE942B316B9176356FE6B80583`.

Instalado em `G:\SteamLibrary\steamapps\userfolder\BeamNG.drive\current\mods\handsonthewheels.zip`. O jogo não foi iniciado durante o desenvolvimento; teste visual pendente do usuário.

Atualização após entrega: usuário confirmou acompanhamento preciso e visibilidade correta na D-Series padrão. Consulte [resultado do teste](RESULTADO-0.1.0.md). A observação anterior de teste pendente descreve o estado na entrega inicial.
