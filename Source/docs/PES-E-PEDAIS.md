# Pés e pedais — beta 0.2.0

O personagem continua sendo um único StaticShape, com a malha e os 55 ossos originais. Quadris, coxas e posições dos joelhos mantêm a postura original sentada. Os pés se posicionam diretamente nos pedais; apenas a canela gira a partir do joelho para acompanhar o tornozelo. Não há ossos novos nem remapeamento dos pesos da skin.

## Comportamento

- O pé esquerdo acompanha a embreagem equipada, inclusive quando ela está solta. Sem um pedal de embreagem reconhecido, fica na posição de repouso original da cabine; não assume o freio.
- O pé direito fica no acelerador por padrão. O freio tem prioridade quando acionado, inclusive se ambos estiverem pressionados. Histerese de 3% para começar e 1% para terminar evita oscilações perto do zero.
- A transferência entre acelerador e freio dura aproximadamente 0,14 s, interpolando diretamente a posição e a orientação dos dois pedais. Com apenas um pedal reconhecido, o pé direito fica nele.
- Posição e orientação vêm de `getLiveTransformWorld()` do prop realmente equipado; `getDataValue()` decide a transferência. Não há eventos de input simulados, consulta assíncrona à física ou alteração dos pedais.
- Replay usa o tempo da gravação para a transferência. Pausa mantém a pose; saltos de tempo ou troca de replay colocam o pé no destino atual, sem terminar uma transferência de outro trecho.
- Reset descarta os vínculos dos pedais, mas reaproveita o personagem carregado. O debug e a malha usam a mesma pose; Targets/Values incluem os contatos dos pés.
- Não há solução de IK para reposicionar joelhos, rotação adicional das coxas ou limite de subida: os transforms das coxas e as posições dos joelhos são os da pose original. Pressionar pedais e transferir o pé entre eles muda apenas o pé e a orientação da canela abaixo do joelho.

## Contatos e skins

`hotw/pedalContacts.json` contém 137 registros medidos das superfícies dos pedais oficiais em metros locais, sem incluir o pivot novamente. O runtime transforma esses vetores pelo prop a cada frame; não lê geometrias nem grava arquivos nessa etapa. Hastes, braços auxiliares e freio de estacionamento não são escolhidos como apoio. Quando existem pads separados, eles têm prioridade.

`hotw/rigged/feet.json` contém o ponto de contato da sola, direção dos dedos e normal superior de cada bota, relativos ao osso `RIG_Hill`. O contato e a normal são medidos na maior superfície coplanar inferior da bota deformada na pose neutra; a direção dos dedos é projetada nesse plano. A direção entre os ossos do pé é apenas uma referência de sentido: ela não coincide com a sola desta skin e não pode definir sua inclinação. O contato fica no centro da superfície medida, sem a projeção por percentil que podia cair fora da bota. Novas skins devem regenerar esses dados juntamente com o padrão de visibilidade descrito em [SKINS-E-VISIBILIDADE.md](SKINS-E-VISIBILIDADE.md).

A medição dos pedais pondera a largura lateral das superfícies. Isso evita escolher uma haste estreita com grande área plana no lugar do pad curvo ou dividido em várias faces, como acontecia no freio do ETK.



Para regenerar os contatos com os arquivos oficiais instalados:

```powershell
python Source/tools/export_pedal_contacts.py --game 'G:/SteamLibrary/steamapps/common/BeamNG.drive'
```

O exportador lê DAE e, nos veículos que oferecem apenas malhas compiladas, CDAE. O leitor segue o [formato oficial de Cached Collada](https://documentation.beamng.com/modding/file_formats/cdae/). Arquivos CDAE comprimidos requerem `zstandard` no ambiente de desenvolvimento; essa dependência não participa da build nem do runtime do mod.

Pedais desconhecidos mantêm a perna em repouso, sem tentar adivinhar um contato no pivot. Um mod de veículo pode fornecer `hotwPedalContact` no prop; alternativamente, o jogador pode criar `settings/hotw/pedals.json` com registros por nome de malha. O arquivo pessoal sobrepõe os contatos incluídos e nunca é substituído pelo instalador. Recarregue a extensão após alterar o arquivo.

```json
{
  "pedals": {
    "example_pedal_pad": {
      "position": [0, 0.02, -0.15],
      "normal": [0, 1, 0],
      "forward": [0, 0, 1]
    }
  }
}
```

Os vetores do exemplo são ilustrativos. `position` aponta para a superfície do pad, `normal` aponta para o motorista e `forward` indica a direção dos dedos ao longo do pad. Vetores inválidos ou quase paralelos são ignorados.

## Validação manual antes do release

1. Em um veículo manual, olhe para os pés ao acelerar, frear e pressionar/soltar a embreagem. Confira contato e orientação da sola no início e fim do curso.
2. Pressione acelerador e freio juntos: apenas o pé direito deve assumir o freio. Solte o freio e confira a volta suave ao acelerador, com a sola alinhada à superfície de cada pedal.
3. Em um automático e no Citybus, confirme que o pé esquerdo permanece em repouso e não procura uma embreagem inexistente.
4. Compare pedais suspensos, pedais de piso e o pedalbox de corrida da Scintilla. Inclua Hopper e H-Series, que têm malhas compiladas.
5. Afaste/rotacione o corpo em Body, inclusive além do alcance original: pés permanecem nos pedais, quadris/coxas/joelhos acompanham a postura original do corpo e mãos permanecem no volante. Abaixo dos joelhos, a malha pode se estender. Ao pressionar pedais, confira que as coxas e os joelhos não se reposicionam. Cancel/Reset restauram a postura.
6. Teste reset do carro, troca de peças/transmissão, impactos e saída/reentrada. Não deve haver recriação do modelo por frame nem colisão com o personagem.
7. Grave um replay com acelerador, freio e embreagem. Confira reprodução, pausa, mudança de velocidade e saltos na timeline com o debug ativo.

A falha de importação dos ossos auxiliares foi reproduzida no jogo em 13/10/2026. O sistema foi depois simplificado por escolha do usuário: rig original e contato direto nos pedais. A variante simplificada passou em 411 poses de pedais, 128 casos de direção e 300 ajustes de largura dos cotovelos nos testes locais. O teste adicional dos pedais no jogo foi cancelado pelo usuário; a validação visual desta variante permanece manual.
