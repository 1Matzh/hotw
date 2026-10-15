# Hands on the Wheel — 0.3.0 beta

Autor do mod: **1Matzh**. Modelos adicionais: **taikoro3**.
Pacote de desenvolvimento/revisão: `Dist/handsonthewheel-beta-0.3.0-character.zip`.

## Interface

- Menu, metadados e logs indicam 0.3.0 beta.
- Abas Body, Hands, Feet, Character e Debug.
- Character contém sete cartões: piloto original, Ada Wong, Brian O'Conner, Dummy Robot, James Bond, Rinoa e T-800 Terminator. Os nomes completos seguem `assets/ac_characters/info.txt`.
- Cada cartão mostra a imagem do próprio modelo, seu nome e autor. O selecionado tem borda laranja e marca de confirmação. Os seis modelos adicionais recebem crédito individual de taikoro3; o piloto original, proveniente do SDK do Assetto Corsa, recebe crédito de Kunos Simulazioni. O autor do mod permanece 1Matzh.
- A aba pode ser usada sem veículo. A seleção é salva globalmente e aplicada ao próximo veículo configurado. Salvar/cancelar uma edição ativa antes de trocar de personagem.
- Troca, conclusão e falhas usam notificações padronizadas do mod. Não há seções vazias para futuras customizações.

## Conferência no jogo

1. Testar cada personagem em um carro com volante/pedais preparados.
2. Girar o volante e acionar acelerador, freio e embreagem. Mãos e pontas dos pés devem acompanhar os contatos, mantendo o corpo no banco e a continuidade das mangas/pernas.
3. Olhar para baixo na câmera do motorista: sem cabeça, pescoço ou acessórios obstruindo a visão. Aberturas necessárias são fechadas, respeitando a geometria de cada roupa.
4. Trocar para câmera externa: cabeça e acessórios voltam conforme a preferência Head. O fechamento interno fica oculto.
5. Alternar Hands, Arms, Body e Head; trocar de personagem e conferir que as preferências foram mantidas.
6. Resetar o veículo, sair para caminhar e reentrar; não deve haver outro personagem, perda de contato ou recriação no reset.
7. Reabrir menu e reiniciar jogo; conferir seleção persistente, calibrações pessoais preservadas e retorno ao Original Driver.

As malhas originais têm complexidades diferentes; Rinoa e T-800 são as opções mais detalhadas. Somente o personagem escolhido é importado. A troca pode precisar compilar o modelo, mas abrir a aba usa apenas miniaturas prontas. A preparação fixa dos binds é feita antes da build. A limpeza mantém apenas os arquivos temporários do ator atual em `temp/hotw/full-body`.

## Validação automática

- `Source/tests/test_characters.py`: sete modelos, nomes globais únicos, triângulos preservados, pesos normalizados, 55 ossos compartilhados, binds, materiais/texturas, miniaturas, contatos dos pés, escolha salva, falhas de importação/salvamento e retorno seguro.
- `Source/tests/test_leg_skin.py`, `test_neck_cover.py`, `test_full_body_rig.py` e `test_pedal_pose.py`: regressão do modelo original, continuidade da roupa, braços e pés.
- `Source/tests/preview_hand_ui.py` + botão Run interaction tests: componentes Vue reais com transporte Lua simulado; cartões/seleção e controles de calibração.
- `Source/tests/build_full_body_validation.py` e `Run-FullBodyValidation.ps1 -CharactersOnly`: importação nativa das sete opções, tornozelos/contatos, um ator, câmera, reset, animação de mãos reutilizada e um conjunto de temporários. O runner exige jogo fechado e restaura a build e as configurações ao terminar. Não produz capturas nessa modalidade.

A aprovação visual final de cabelo, roupas e acessórios em diferentes carros continua sendo parte da revisão manual.
