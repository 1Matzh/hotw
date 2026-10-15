# Referência de postura dos pés — 0.2.0 beta

## Pesquisa e interpretação para a animação

[JSME, 2014: Design of pedal characteristics using mechanical properties of human lower limbs](https://www.jstage.jst.go.jp/article/transjsme/80/809/80_2014bms0019/_article/-char/ja) descreve o uso do tornozelo nos pequenos ajustes do acelerador e na troca acelerador/freio, e maior participação da perna na embreagem. Isso apoia manter a coxa perto da pose sentada durante os movimentos pequenos.

[Tjolleng, Yang e Jung, 2022: Analysis of Leg Muscle Activities and Foot Angles while Pressing the Accelerator Pedal by Different Foot Postures](https://www.mdpi.com/2076-3417/12/24/13025) compara postura natural e girada em um carro real. O estudo descreve o giro pelo calcanhar como uma forma de reduzir o movimento da perna e também relata maior esforço muscular na postura girada. O pedal de piso usado tinha inclinação de 70° solto e 60° pressionado: a inclinação real do pedal importa. Esses valores de um veículo não definem ângulos obrigatórios para todos os carros.

[Fujita et al., 2021: Kinematic and Electrophysiological Characteristics of Pedal Operation by Elderly Drivers during Emergency Braking](https://pmc.ncbi.nlm.nih.gov/articles/PMC8303510/) encontrou movimentos por giro, deslizamento e combinações dos dois. A troca pode incluir deslocamento do calcanhar e participação do quadril/joelho, com diferenças entre motoristas. Portanto, um calcanhar matematicamente imóvel não é uma regra universal.

## Aplicação no mod

- A pose sentada é a referência. O joelho acompanha discretamente a ponta lateralmente, até 3 cm; profundidade varia até 2,5 cm; subida fica entre zero e 2 cm. Esses limites são escolhas de animação para esto personagem, não limites anatômicos extraídos dos estudos.
- A revisão anterior limitava o giro automático a 25° e a inclinação a 15°–80°, permitindo mudar o apoio. Esse método permanece como fallback; o padrão atual reproduz os três ajustes aprovados do SBR, em coordenadas relativas à superfície e com offsets adaptados ao tamanho de cada pad.
- Ponta permanece no contato animado; quadril fica no banco. Uma calibração pessoal continua tendo prioridade e pode escolher outra pose.
- A calça recebe mistura gradual entre os ossos existentes da canela e do tornozelo. Isso acomoda variações de comprimento sem exigir uma subida grande do joelho. A preparação preserva a aparência neutra, os triângulos, os inverse binds e os 55 ossos; não há trabalho de vértices ou arquivos por frame.

## Pose de referência fornecida pelo usuário

O usuário salvou os três pedais do SBR em 14/10/2026. A cópia aprovada está em `Source/assets/foot_reference/sbr-pedals.json`; `export_foot_defaults.py` converte o contato salvo, offsets e rotações para o referencial da superfície original. O ZIP inclui `hotw/pedalDefaults.json`, usado em qualquer pedal reconhecido da mesma função. A lateral/comprimento do offset são proporcionais ao tamanho da face; orientação permanece relativa à superfície. Configurações pessoais continuam tendo prioridade. Copiar os mesmos números locais entre props com eixos diferentes não produz necessariamente a mesma pose.

Para a deformação, o segmento longo da calça usa extensão axial linear entre Shin e um nó Foot já existente, cuja rotação acompanha a canela. Os pesos originais da ponta da bota foram incorporados a Hill preservando sua aparência neutra, liberando Foot para esse controle. A orientação da bota afeta só o punho final; misturar sua rotação ao longo de toda a canela causava uma dobra artificial quando o pedal afundava. O esqueleto continua com 55 ossos.
