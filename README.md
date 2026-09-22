# HandsOnTheWheels

Mod experimental para adicionar braços e mãos acompanhando o volante na câmera interna do BeamNG.drive.

**Estado:** protótipo local 0.2.0 com braços do Assetto Corsa e reprodução de poses pré-calculadas, para giros de até 45° por lado. Malha de diagnóstico simplificada e sem texturas; aguarda teste no jogo. Os marcadores da versão 0.1.0 já foram validados na D-Series padrão.

Teste: D-Series com volante original, câmera do motorista, volante inicialmente reto. Observe encaixe, sentido do movimento e desempenho. Fora de ±45°, os braços somem e os marcadores continuam. Para desativar apenas os braços no console GE Lua: `extensions.hotw.setArmsEnabled(false)`.

O cache de poses local usa o modelo do SDK e a animação `bmw_1m/animations/steer.ksanim` da instalação do usuário. Não é IK nem reprodução nativa de skinning no BeamNG. A autorização de redistribuição desses assets não foi verificada.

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
