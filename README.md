# HandsOnTheWheels

Mod experimental para adicionar braços e mãos acompanhando o volante na câmera interna do BeamNG.drive.

**Estado:** 0.5.0 — animação esquelética nativa de direção, IK e ajustes por volante em **Pausa → Mods → HandsOnTheWheels**. Abas Hands, Arms e Debug, com prévia contínua e perfis salvos pelo jogador. O referencial dos braços usa o eixo do volante e a orientação da cabine, independentemente dos eixos da malha. Sem envio de polígonos por frame.

Os assets são locais do Assetto Corsa; autorização de redistribuição não verificada. O protótipo animado anterior permanece em Source/experiments, fora do pacote instalado.

## Documentação

- [Como testar a versão atual](Source/docs/TESTE-0.1.0.md)
- [Proposta, viabilidade e arquitetura](Source/docs/PROJETO.md)
- [Plano de protótipo e critérios de aceitação](Source/docs/VALIDACAO.md)

## Organização

- `Source/`: código editável, perfis, documentação e ferramentas de build/instalação.
- `Dist/`: somente o ZIP do mod, gerado a partir de `Source/mod/`. Não editar diretamente.

Build: `powershell -ExecutionPolicy Bypass -File Source/tools/Build.ps1`

Instalação: `powershell -ExecutionPolicy Bypass -File Source/tools/Install.ps1`

O instalador usa a pasta de usuário indicada pelo launcher e copia somente `handsonthewheels.zip`. Não altera arquivos originais do jogo. Feche o jogo antes de atualizar.

## Direção inicial

O mod identifica o prop de direção e aplica o perfil da malha do volante, compartilhado entre carros. Volantes sem perfil precisam de calibração. Os testes de pose cobrem o D-Series e o Bolide; suporte irrestrito a veículos de terceiros ainda depende das convenções dos respectivos props.

O rig atual usa a animação importada como base. O IK corrige o contato, os cotovelos e a orientação dos antebraços; as passagens de soltura e troca de pegada continuam derivadas do clip. Veja [correções e validação de pose](Source/docs/CORRECOES-IK-2026-09-29.md).
