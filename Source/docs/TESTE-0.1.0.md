# Teste manual — 0.1.0

Esta versão mostra marcadores de contato, ainda sem braços ou malhas de mãos. O encaixe inicial é experimental. Versão identificada pelo launcher: BeamNG.drive 0.39.4.0.

## Instalação e organização

`Source/mod/` contém os arquivos que entram no jogo. `Source/tools/Build.ps1` gera `Dist/handsonthewheels.zip`; `Install.ps1` instala esse ZIP e compara os hashes. Versões instaladas anteriores são preservadas em `Source/backups/` durante atualizações.

Pasta de mods identificada: `G:\SteamLibrary\steamapps\userfolder\BeamNG.drive\current\mods`.

Não editar o ZIP nem arquivos originais do jogo. Alterar Source, gerar Dist e reinstalar com o jogo fechado.

## Primeiro teste

1. Abra o jogo depois da instalação. Confirme que o mod está ativo no gerenciador.
2. Entre em Free Roam com uma Gavril D-Series convencional e volante original. Evite inicialmente versões de corrida e volantes Nomi/Arnida.
3. Selecione a câmera interna do motorista. A opção do jogo que oculta o volante deve estar desativada.
4. Procure duas esferas, ciano e vermelha, além de um pequeno centro amarelo e linhas de referência.
5. Gire devagar para ambos os lados. Observe se as esferas acompanham o aro, se estão no mesmo plano e se o centro amarelo coincide com o centro do volante.
6. Dirija alguns metros, olhe para os lados e teste uma curva rápida. Verifique se os marcadores permanecem ligados ao volante.
7. Troque para câmera externa: os marcadores devem sumir. Volte à interna e resete o carro: devem reaparecer sem duplicação.

O raio inicial é 19 cm; não foi medido na malha. A cor identifica cada ponto, mas não garante esquerda/direita correta até a calibração. Este teste aceita giros completos dos marcadores; braços reais precisarão de lógica de reposicionamento.

## Feedback útil

Informe a configuração do carro, se os marcadores apareceram, se acompanham o giro e onde ficam deslocados. Uma captura com volante reto e outra com giro parcial ajudam a calibrar centro, plano e raio.

Se nada aparecer, abra o console do jogo, selecione o contexto **GE Lua** e execute:

```lua
extensions.hotw.diagnostics()
```

Se o console informar que `hotw` não existe, teste o carregamento manual:

```lua
extensions.load('hotw')
setExtensionUnloadMode('hotw', 'manual')
```

Depois execute o diagnóstico novamente. O log do jogo usa o identificador `hotw`. Não precisa enviar o log inteiro: podemos inspecionar o arquivo local após seu teste.

## Comandos opcionais, contexto GE Lua

```lua
extensions.hotw.setEnabled(false)   -- desligar
extensions.hotw.setEnabled(true)    -- ligar
extensions.hotw.setAllCameras(true) -- inspecionar também por fora
extensions.hotw.setAllCameras(false)
extensions.hotw.reload()           -- reler perfis e liberar tentativa após erro
```

Para remover, desative o mod no gerenciador e reinicie o jogo. Remoção completa: com o jogo fechado, remova somente `handsonthewheels.zip` da pasta de mods.

## Limitações conhecidas

- Apenas as malhas `pickup_steeringwheel` e `pickup_steeringwheel_airbag` possuem perfil inicial.
- Renderização de diagnóstico; não representa qualidade visual final, skinning nem IK.
- A leitura da transformação foi baseada em código do editor instalado, mas ainda depende de validação no jogo para props comuns e para a ordem do callback de renderização.
- Visibilidade após destruição/desprendimento do volante não está garantida: dados GE podem não refletir imediatamente o estado do contexto Vehicle Lua.
- Não foi validado em VR, multiplayer ou diferentes versões do jogo.
