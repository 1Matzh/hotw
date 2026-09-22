# Plano de validação

Estado atual: protótipo de marcadores 0.1.0 implementado, instalado e validado visualmente pelo usuário na D-Series padrão. Acompanhamento do volante e troca de câmera confirmados; precisão numérica, reset e demais cenários não foram explicitamente validados. Consulte [resultado e evidências](RESULTADO-0.1.0.md) e [instruções da versão](TESTE-0.1.0.md).

## Etapa 0 — ambiente e acesso

Registrar versão exata do jogo, diretórios de instalação e de usuário, ferramentas 3D disponíveis e veículo oficial escolhido. Consultar exemplos locais e APIs expostas para responder:

- Como ler a rotação efetivamente usada pelo volante visual?
- Como obter ou reconstruir seu referencial na configuração escolhida?
- É possível carregar uma malha com rig e controlar ossos, ou ao menos a posição de um clip?
- Se não, é possível atualizar os segmentos de um braço rígido a cada quadro?
- Qual contexto executa cada parte e como os dados chegam à renderização?

Critério de saída: um experimento mínimo movendo um objeto visível a partir da direção. Guardar código reproduzível, versão e captura. Se nenhum backend permitir controle útil, registrar a limitação antes de modelar braços detalhados.

## Etapa 1 — contato simples

Usar geometria própria simples, um carro, um perfil manual e câmera interna. Mostrar marcadores de centro, eixo e alvos das mãos. Começar com uma faixa pequena de giro, declarada pelo experimento.

Critérios propostos: erro entre marcador da mão e alvo de até 1 cm em repouso; ausência de saltos em movimento lento; comportamento consistente à esquerda e à direita. Essa tolerância é uma meta de engenharia, não um resultado medido.

## Etapa 2 — braços

Adicionar ombro, cotovelo e punho. Validar o backend escolhido antes de preparar a arte final. Testar alcance, orientação da palma, singularidades e contato visual dos dedos. Comparar o resultado com braços segmentados caso o rig não esteja acessível.

Critério: pose contínua na faixa declarada, sem inversões súbitas do cotovelo. Limitações de deformação devem ser explícitas. Não aceitar braço que apenas gira inteiro em torno do volante como solução completa.

## Etapa 3 — uso real

Testar veículo parado e em movimento, piso irregular, direção rápida, inversões, pausa, câmera olhando para os lados, troca de câmera, reset, troca de veículo e recarga do mod. Em colisões que invalidem o encaixe, aceitar ocultação segura no MVP.

Verificar ausência de efeitos sobre direção e física. Medir tempo de quadro com e sem mod, nas mesmas condições, registrando hardware, resolução e cenário. Definir orçamento de desempenho com base nessa medição.

## Etapa 4 — ampliar giro e carros

Adicionar soltura e reposicionamento das mãos para o curso completo; testar reversões durante a transferência. Criar um segundo perfil com geometria diferente e verificar que a adaptação exige dados, sem duplicar o algoritmo. Depois incluir veículo de terceiro e direção à direita.

## Registro obrigatório por experimento

| Campo | Valor inicial |
| --- | --- |
| Identificador e data | A preencher |
| Versão do jogo | A preencher |
| Veículo e configuração | A preencher |
| Hipótese e API inspecionada | A preencher |
| Passos para reproduzir | A preencher |
| Resultado observado | Não executado |
| Evidência: captura, vídeo ou log | A preencher |
| Limitações e decisão seguinte | A preencher |

## Primeiro resultado útil

Um vídeo curto no jogo mostrando os marcadores das duas mãos acompanhando o volante de um carro, com o experimento reproduzível. Isso valida a integração básica antes de investir em conversão de assets, animações refinadas e compatibilidade ampla.
