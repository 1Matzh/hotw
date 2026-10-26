# Navegação das abas

Q volta uma aba e E avança. Os ícones SVG nas extremidades apenas indicam as
teclas, sem clique, foco de botão ou efeito ao passar o mouse.

O BeamNG nem sempre encaminha as letras como `keydown` para o CEF. O menu usa
um `HotwTabsNavigation` temporário, com os controles `keyboard0/q` e `keyboard0/e`,
que emite `HotwTabInput`. A alternativa DOM permanece disponível e as duas
fontes são deduplicadas. Nenhum arquivo de bindings do jogador é alterado.

O nome não termina em `ActionMap`: `core_input_bindings.notifyGE` apaga os
bindings desses mapas ao reconstruir os controles. O mapa privado do menu
segue a mesma exceção dos mapas do editor e pode ser reaberto após dirigir.

O painel renova a ativação a cada segundo, libera o mapa ao fechar ou entrar
em um campo de texto e tem uma expiração de três segundos no motor para o
caso de perda da interface. O módulo só é carregado quando o menu é aberto.

Enquanto há um editor aberto, o painel bloqueia troca de abas e cliques que
fechariam sua interface, exibindo a orientação para salvar ou cancelar. Um
guard privado na rota atual do pause cobre também Back/Escape no motor. Só
a chave `hotwCalibrationEditing` é removida ao fechar, terminar a edição ou
expirar a presença do painel; guards do jogo e de outros mods são preservados.
Os botões de edição dos pés e da alavanca são movidos por Teleport para o
mesmo rodapé fixo usado pelo corpo e pelas mãos no volante.

## Validação em 25/10/2026

- `test_native_tab_input.py`: assinatura dos bindings, push/pop e expiração.
- `test_tab_navigation.py`: bloqueios, ponte nativa e prevenção de troca dupla.
- `test_tab_navigation_browser.py`: fallback DOM e renderização das abas.
- `Run-TabNavigation.ps1`: menu real no BeamNG 0.40.3, ações C++ disparadas por
  `ActionMap.triggerBindingByNameDigital`, passagem por todas as abas e liberação
  ao sair, reconstrução dos controles e duas reaberturas. Também verifica
  alterações repetidas da extensão das pernas na interface real, com pedais
  próximos e distantes e sem reconstruir o personagem. Não gera eventos DOM
  para validar o caminho nativo separadamente.

O helper de controle do computador não inicializou nesta sessão; portanto,
o teste nativo acionou os bindings pela API do motor, sem simular uma pressão
física do teclado. Relatório: `Source/experiments/tab-navigation-20261024/native-result.json`.
O runner sempre restaura o pacote normal, inclusive em caso de falha.
