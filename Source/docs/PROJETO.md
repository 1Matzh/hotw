# Proposta e viabilidade

Pesquisa inicial: 22/09/2026. Versão instalada do BeamNG.drive ainda não identificada. Este documento distingue recursos documentados, propostas e questões a validar no jogo.

Atualização: instalação identificada como 0.39.4.0. Protótipo 0.1.0 de marcadores implementado, instalado e validado visualmente pelo usuário na D-Series padrão. Veja [resultado](RESULTADO-0.1.0.md). A arquitetura abaixo permanece como proposta para braços completos; a decisão específica deste experimento está em [IMPLEMENTACAO-0.1.0.md](IMPLEMENTACAO-0.1.0.md).

## Objetivo

Exibir braços e mãos na câmera interna, acompanhando o volante com contato convincente, sem interferir na física ou nos comandos do veículo. Começar com um carro e ampliar por perfis reutilizáveis.

## Avaliação

| Resultado desejado | Avaliação inicial |
| --- | --- |
| Exibir mãos simples acompanhando um volante em um carro | Plausível; exige prova no jogo |
| Braços com cotovelos e punhos naturais | Condicionado ao caminho de renderização e animação acessível ao mod |
| Soltar e reposicionar as mãos em grandes giros | Trabalho adicional de animação e lógica de estados |
| Reutilizar o sistema em vários carros | Plausível com calibração por veículo/configuração |
| Funcionar perfeitamente em qualquer carro sem configuração | Não demonstrado; não prometer |
| Copiar modelo e animação do Assetto Corsa e usar diretamente | Não é um pipeline confirmado |

Não há base para atribuir uma porcentagem de sucesso. A maior incerteza não é calcular posições das mãos: é aplicar as poses ao modelo no BeamNG, com estabilidade e desempenho.

## Evidências e limites

O BeamNG documenta props como malhas rígidas animáveis, inclusive para volantes, ligadas a sinais de electrics e a uma referência de três nós. Isso sustenta investigar um protótipo visual segmentado. Não demonstra skinning ou controle arbitrário de ossos. [Fonte oficial: Props](https://documentation.beamng.com/modding/vehicle/sections/props/).

TSStatic documenta reprodução de uma sequência ambient. Uma sequência automática não equivale a poder selecionar sua posição pelo ângulo do volante, combinar animações ou escrever transformações de ossos. Esses acessos continuam pendentes de inspeção e teste. [Fonte oficial: TSStatic](https://documentation.beamng.com/modding/levels/level_classes/tsstatic/).

O pipeline de veículos também distingue props de malhas deformáveis. Um esqueleto físico JBeam não deve ser confundido com um rig de animação de personagem. [Modelagem](https://documentation.beamng.com/modding/vehicle/vehicle-art/modeling/) e [Introdução ao JBeam](https://documentation.beamng.com/modding/vehicle/intro_jbeam/).

O documento de pipeline da Kunos descreve clips de animação do piloto e configuração via driver3d.ini. Portanto, compatibilidade com mods no Assetto Corsa não prova adaptação procedural universal: clips e ajustes por carro também permitem esse resultado. A fonte consultada é uma reprodução do documento original; conferir o SDK instalado antes de trabalhar em conversores. Esta conclusão se refere ao pipeline descrito, não a todas as extensões modernas do jogo. [Kunos Car Pipeline 1.03, reprodução](https://manualzz.com/doc/30219394/assetto-corsa-car-pipeline-1.03-asset-creation-pipeline-t...).

Mods com personagens ou armas podem usar outras técnicas. Sua existência não comprova que a API necessária esteja disponível. A pesquisa também não permite afirmar que nenhum mod semelhante exista.

## Assets e referência do Assetto Corsa

Separar quatro componentes: malha, rig/pesos, clips de animação e lógica de execução. Converter os três primeiros não transporta a lógica do motor de origem.

Para avaliar um asset existente, registrar autor, origem, licença e permissão para adaptação e distribuição no BeamNG. Disponibilidade para download, compra do jogo ou presença no SDK não será tratada como autorização de redistribuição. Não foi verificada a licença de nenhum asset específico.

Prioridade: braços próprios simplificados para o experimento; depois modelo próprio ou de terceiro com condições compatíveis. Se houver autorização para usar um modelo de Assetto Corsa, avaliar formatos de origem, rig, materiais e retargeting separadamente. Não depender de extração de arquivos protegidos nem incluir assets de terceiros sem origem documentada.

## Arquitetura proposta, ainda não implementada

Fluxo: estado do veículo → adaptação do sinal e referencial → alvos das mãos → pose dos braços → backend visual.

1. **Adaptador do veículo:** obter estado relevante no contexto Lua adequado; determinar sinal, escala, limites e sentido do volante visual. Não assumir que input normalizado, esterçamento das rodas e rotação do volante sejam iguais.
2. **Perfil:** definir centro, orientação, raio e pontos de contato do volante; âncoras dos ombros; medidas do rig; lado do motorista; referências de nós e configurações compatíveis.
3. **Gerador de alvos:** girar pontos de contato no espaço local do volante e transformá-los para o referencial do veículo. Não fixar os braços à câmera, pois olhar ao redor não deve mover as mãos para fora do volante.
4. **Pose:** se o backend permitir, usar cinemática inversa de dois segmentos por braço, com direção preferida do cotovelo e limites de alcance. Ajustar também orientação do punho e pegada dos dedos. A matemática de IK não garante acesso ao renderizador.
5. **Backend visual:** encapsular aplicação da pose. Caminho preferido: rig com deformação por ossos, se acessível. Alternativa experimental: segmentos rígidos animados, com limitações visuais nas articulações. Outra possibilidade: clips pré-calculados, se for possível controlá-los pelo sinal de direção. Nenhuma dessas integrações está validada.
6. **Ciclo de vida:** criar e limpar estado ao trocar veículo, resetar, recarregar o mod ou mudar câmera; ocultar com motivo diagnosticável quando faltar perfil ou a referência se tornar inválida.

Movimento do veículo, vibração e transformações devem ser avaliados no mesmo referencial e com sincronização suficiente para evitar atraso aparente. Qualquer transferência entre contextos Lua deve ser medida, sem presumir que seja gratuita ou instantânea.

## Por que não basta girar os braços

Em pequenos ângulos, as mãos podem manter pontos fixos no aro e os cotovelos compensam. Em múltiplas voltas isso produz posturas impossíveis. Uma fase posterior precisa de estados como segurando, soltando, transferindo e retomando contato, com transições estáveis ao inverter a direção. Não repetir ângulos módulo 360 indiscriminadamente: isso pode provocar saltos e perder o estado da pegada.

## Compatibilidade

Separar algoritmo compartilhado de dados de encaixe. Posição do banco, inclinação da coluna, raio do volante, configuração de peças e proporções do piloto variam. Um perfil por modelo pode não bastar para todas as configurações.

Começar com cadastro manual. Investigar detecção de props como auxílio, com confirmação visual e ajuste manual; nomes e convenções de mods não devem ser tratados como universais. Veículos sem perfil devem permanecer utilizáveis, com o efeito desativado.

## Padrões do projeto

- Documentação em português; identificadores de código em inglês.
- Prefixo hotw para recursos próprios, evitando colisões com outros mods.
- Unidades explicitadas nos nomes: metros e radianos no cálculo proposto; conversões na fronteira com APIs que exijam graus.
- Registrar eixos, origem, lateralidade e transformações de cada formato antes de converter assets.
- Manter lógica de pose separada de APIs do jogo e dados de veículos.
- Não sobrescrever arquivos originais; empacotar o mod de forma independente.
- Não apresentar funções sugeridas como APIs existentes antes de verificá-las.
- Registrar versão do jogo, veículo/configuração, resultado e evidências de cada experimento.
- Registrar origem/licença dos assets e decisões que alterem a arquitetura.

## Fora do primeiro escopo

Troca de marcha, freio de mão, interação com botões, corpo inteiro, colisão física do piloto, multiplayer, VR e compatibilidade universal. Esses itens podem ser revisitados após a prova básica.
