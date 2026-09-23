# HandsOnTheWheels

Mod experimental para adicionar braços e mãos acompanhando o volante na câmera interna do BeamNG.drive.

**Estado:** protótipo local 0.2.4 com braços do Assetto Corsa, referência do volante original e correção de contato das duas mãos e direção dos cotovelos por IK no processo de geração das poses. Faixa de ±60°. Correção aguardando teste visual; acompanhamento e desempenho da base já confirmados pelo usuário.

Teste: D-Series com volante original, câmera do motorista, volante inicialmente reto. Observe encaixe, sentido do movimento e desempenho. Fora de ±60°, os braços somem e os marcadores continuam. Para desativar apenas os braços no console GE Lua: `extensions.hotw.setArmsEnabled(false)`.

O cache local usa o modelo do SDK e a animação `bmw_1m/animations/steer.ksanim` da instalação do usuário. O IK bilateral é pré-calculado com preferência dos cotovelos para fora e para baixo, com ombro fixo e comprimentos preservados; o BeamNG interpola a malha de diagnóstico, sem skinning nativo. O ponto de pegada ainda precisa de calibração visual. A autorização de redistribuição desses assets não foi verificada.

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
