# HandsOnTheWheels

Mod experimental para adicionar braços e mãos acompanhando o volante na câmera interna do BeamNG.drive.

**Estado:** 0.3.1 — validação visual de modelo Collada exportado, com texturas. Pose neutra temporariamente estática; o modelo acompanha o carro, sem animação de direção nesta etapa. Sem envio de polígonos por frame. Aparência e FPS aguardam teste no jogo.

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

Validar primeiro o controle visual dos braços em um único veículo oficial. Depois evoluir para animação natural e perfis de compatibilidade. Suporte automático a qualquer carro é uma ambição, não uma capacidade confirmada.

Usar um modelo próprio simples no protótipo. Assetto Corsa serve como referência visual e de pipeline; importar seus arquivos não substitui a implementação de animação no BeamNG.
