# Identificação e ancoragem dos volantes — 30/09/2026

O sinal `steering` também anima colunas, eixos, paddles, botões e emblemas. Contar todos esses props como volantes bloqueava tanto a injeção dos braços quanto o editor. `wheelSelector.lua` agora usa a mesma seleção na injeção, na renderização e nas configurações. O catálogo oficial identifica as malhas de volante e as auxiliares; volantes de mods também podem ser identificados pelo nome e pelo prop de direção disponível.

Alguns volantes não declaram `baseTranslationGlobal` no JBeam: o BeamNG calcula essa origem a partir da própria malha. Clonar somente o JBeam para o prop dos braços fazia essa origem ser recalculada a partir da malha neutra, normalmente perto de `(0, 0, 0)`. Por isso o esqueleto aparecia no root do carro ou no meio do ônibus. A renderização copia agora `getBaseTranslationGlobal()` do volante real para o prop auxiliar, uma vez por ligação, conservando o modo rígido/elástico e os offsets do volante. O banco não participa dessa identificação.

Os perfis continuam associados a `originalMesh`/`mesh`, preservando as calibrações compartilhadas entre veículos. A área Debug informa se o volante equipado tem ou não uma configuração salva pelo jogador. Ajustes apenas em prévia não marcam um volante como salvo.

## Verificação

- `test_wheel_selector.py` verifica as 374 peças oficiais de volante, inclusive 18 peças que contêm vários props de direção, além de colisões com as 43 malhas auxiliares, ordem dos props, malhas renomeadas, volantes de mods e props ocultos/desativados. O SBR usa uma malha única com paddles integrados; esse volante completo permanece selecionável.
- Os testes de runtime, perfis, referencial, ator e cache passaram. O teste completo de IK também passou, incluindo a retomada em ±270°.
- A prévia local do componente Vue passou nos estados salvo/não salvo, troca de volante, prévia sem salvar, Save e fechamento/reabertura do menu.
- O teste nativo curto confirmou origens idênticas entre volante e prop auxiliar em Citybus, Covet, ETK800 e D-Series. A evidência está em `Source/references/wheel-validation/anchor-comparison.json`.

A rodada completa usa `Run-WheelValidation.ps1`, testa os modelos oficiais com volante e exige distância menor que 2 mm entre a origem do prop auxiliar e a do volante real. O teste não salva calibrações e restaura a build normal ao terminar. Seu relatório fica em `Source/references/wheel-validation/report.json`.

Resultado final: 38 configurações nativas aprovadas em 37 modelos, incluindo o ETK800 com paddles em um caso extra. A rodada foi concluída em duas etapas; as 28 primeiras capturas válidas foram preservadas e os dez casos restantes passaram após a correção da classificação do SBR. Todas as origens do prop auxiliar coincidiram com as dos volantes reais dentro da tolerância de 2 mm. Os hashes dos perfis foram preservados em cada etapa. A lista contém 62 perfis nos veículos completos e 18 nos modelos simplificados de tráfego.
