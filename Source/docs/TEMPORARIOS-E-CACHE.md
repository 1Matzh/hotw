# Temporários do Hands on the Wheel

## Limpeza do projeto após a 0.4.0

`Source/tools/Clean.ps1` mostra uma prévia; `-Apply` remove ZIPs de teste/gravação, backups intermediários e capturas/logs em experiments e references. Preserva modelos editáveis, texturas-fonte, calibrações, relatórios JSON, o ZIP normal e backups com sufixo `-release.zip`. A mídia final do vídeo fica em `Media/` e não é alvo da limpeza. Os roteiros e builders exclusivos da edição de vídeo foram retirados após o lançamento.

## Arquivos gerados no jogo

O importador nativo exige arquivos para carregar as malhas. A animação atualiza os ossos em memória: não grava DAE/CDAE por frame. Ajustar os pés também não gera modelos novos.

Todos os arquivos de trabalho persistentes ficam em `temp/hotw`, divididos em `full-body`, `rig-cache` e `pedals`. As configurações do jogador continuam em `settings/hotw`.

O helper `rigCache.nativeShape` compila o DAE com `compileCollada` para um binário `*_native.cdae` na mesma pasta e carrega esse binário. Usar um nome-base diferente evita que o gerenciador de recursos trate o CDAE como cache do DAE original e importe novamente a origem. A compilação pode criar um intermediário no caminho legado duplicado do jogo; o helper remove esse intermediário antes de criar o personagem e remove as pastas legadas somente se estiverem vazias. Os metadados de materiais criados pelo compilador são associados à geração; um arquivo de materiais preexistente é preservado.

## Limites e limpeza

- `/temp/hotw/full-body/`: uma geração do personagem carregado. Reset e troca de veículo reutilizam o mesmo modelo. Ao descarregar a missão/extensão, o renderer libera os objetos nativos e limpa essa geração. Na próxima criação, remove resíduos de sessões interrompidas antes de importar o modelo.
- `/temp/hotw/rig-cache/`: poses preparadas das mãos. Durante a troca, a geração carregada e sua substituta são preservadas; depois fica apenas a ativa. Salvar/mudar a configuração ou trocar o volante pode gerar um novo DAE. Sair da missão limpa os arquivos.
- `/temp/hotw/pedals/`: cópia temporária usada para extrair superfícies de modelos comprimidos ou com extensões incorretas. A medição fica em memória. Os arquivos e objetos da extração são removidos ao terminar, inclusive em caso de falha. O início de uma nova extração e a limpeza da extensão também removem resíduos anteriores.

As versões anteriores deixavam o CDAE compilado em `/temp/temp/hotw/`, separadamente do arquivo de origem. A limpeza continua incluindo essas pastas legadas, os metadados `.asset.json` e os scripts associados. Inclui também as antigas pastas de rig em `/settings/hotw/rig-cache/` e `/temp/settings/hotw/rig-cache/`. Não remove o `temp` geral do jogo nem pastas legadas com arquivos alheios.

`rigCache.lua` compartilha a política entre os três sistemas. A limpeza exige pasta, prefixo, identificador numérico e extensão conhecidos. Preserva arquivos alheios, configurações pessoais, geometrias dos veículos e os arquivos da geração explicitamente mantida. Não varre nem apaga o temp inteiro do jogo.

Uma interrupção abrupta pode deixar a geração ativa ou uma extração incompleta. A próxima carga do mod remove esses resíduos. Esse comportamento não depende de executar uma limpeza em cada frame.

## Pasta duplicada e materiais gerados pelo jogo

`current/temp/temp` pertence ao espaço de cache do BeamNG. O importador pode recriar a árvore `temp/temp/hotw` durante uma compilação; remover os intermediários próprios altera a data das pastas mesmo que elas apareçam vazias depois. A rotina automática nunca remove `current/temp` nem `current/temp/temp`. Remove somente arquivos de gerações reconhecidas do HOTW e diretórios privados vazios. Arquivos de outros mods, subpastas com conteúdo e extensões desconhecidas são preservados.

O importador também pode gravar `main.materials.json` junto do caminho virtual de um DAE distribuído. Esses arquivos aparecem fisicamente em `current/hotw/rigged` ou, nos primeiros testes da 0.3.0, em `current/hotw/skins/<id>`. Na inspeção de 15/10/2026, os materiais dos seis personagens ainda tinham a data daquela primeira importação. São descrições de materiais geradas pelo motor, não novos personagens ou configurações do jogador. A limpeza automática do cache não apaga essa árvore. As fontes adicionais atuais usam `.xml`, e só a escolhida é compilada em `temp/hotw/full-body`; isso evita importar os seis DAEs inativos.

`test_rig_cache.py` inclui sentinelas de outro mod em `temp/temp`, materiais fora do cache, nomes com extensões parecidas, caminhos com `..` e subdiretórios com conteúdo. Todos devem sobreviver às 100 trocas e 100 importações simuladas. A validação nativa dos sete personagens também mantém apenas uma geração do corpo.

## Problema identificado em 14/10/2026

Foram encontrados 161 CDAEs antigos do corpo em `temp/temp/hotw/full-body`, somando 196.782.360 bytes (187,67 MiB), e 28 probes compilados de pedais. O renderer limpava apenas a pasta dos arquivos de origem. A rotina antiga dos probes também não cobria o espelho do importador nem erros intermediários. A revisão passou a limpar ambos.

Os diagnósticos normais (`settings/hotw_render_diagnostics.json`) sobrescrevem um único arquivo. Capturas `hotw_fullbody_*.png`, relatórios e arquivos de probes em `settings` vêm dos testes de desenvolvimento e não estão na build. Os testes também guardam evidências em `Source/experiments`, fora do pacote distribuído. Não confundir esses registros de desenvolvimento com arquivos gerados pelo uso normal do mod.

## Validação

`test_rig_cache.py` simula 100 trocas de poses e 100 imports do corpo, com CDAEs espelhados e metadados, verificando que o total permanece limitado e que arquivos alheios e modelos ativos são preservados. `test_pedal_cleanup.py` injeta 20 falhas em diferentes etapas da extração nativa e verifica a liberação dos arquivos e objetos parciais. Os testes da geometria verificam que a extração continua reconhecendo os pedais.

O teste nativo `Run-FullBodyValidation.ps1 -FeetOnly` também confere o cache após edição/reset, descarrega o personagem, verifica a limpeza, recria o modelo e verifica a limpeza novamente. As configurações pessoais são restauradas ao terminar.

Evidência nativa: `Source/experiments/fullbody-test-20261014-124513`. Foram observadas uma geração do corpo e uma pose preparada carregadas, zero probes após extração e zero gerações nos três caches após descarregar. A recriação manteve o mesmo limite e a limpeza final novamente zerou os caches. A inspeção física das seis pastas confirmou zero arquivos ao terminar; os CDAEs antigos acumulados foram removidos.

Validação da organização em uma única pasta: `Source/experiments/fullbody-test-20261014-131443`. O teste passou com o CDAE `*_native.cdae` junto do DAE e dos scripts em `/temp/hotw/full-body/`, sem arquivos em `/temp/temp/hotw/` após carregamento e recriação. A inspeção física confirmou que a pasta duplicada deixou de existir. Edição dos dois pés, salvamento, reset, pose nativa e aparência do personagem também foram conferidos.


### Referências dos pedais na 0.3.0

O fluxo atual usa o prop nativo e não inicia descoberta/importação de modelos dos veículos. Não gera arquivos temporários de medição nem salva contatos automaticamente. Apenas o Save do editor grava a calibração manual em `settings/hotw/pedals.json`. A limpeza de temporários preserva essas configurações. Se houver seções extras de builds experimentais nesse arquivo, elas são preservadas como metadados pelo editor; não há migração ou remoção automática.


### Cores dos personagens

As texturas personalizadas ficam em `temp/hotw/appearance/`, separadas das malhas. Durante Apply, a versão anterior é mantida até a nova ficar pronta; depois é removida. Só os PNGs dos grupos modificados do personagem ativo permanecem. Troca/descarregamento limpa os arquivos privados reconhecidos; a preferência é salva em `settings/hotw/character.json` e permite regeneração. Nenhuma textura é gerada por arraste do seletor ou em frames normais após a conclusão.
