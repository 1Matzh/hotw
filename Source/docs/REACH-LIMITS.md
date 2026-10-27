# Limite anatômico dos membros

Settings → General → Limit limb stretching é desativado por padrão, inclusive
ao migrar preferências antigas sem essa opção. Uma escolha explícita salva
é preservada. Pode ser ativado para limitar o alcance; nenhum ajuste salvo
de corpo/mãos/pés é reescrito.

`reachLimits.lua` faz uma última solução de duas juntas após volante,
marchas, pedais e idle. Os ombros/quadris ficam fixos e cada segmento conserva
seu comprimento anatômico, já ajustado pela escala do corpo. O alvo próximo
faz o cotovelo/joelho dobrar; o alvo fora do alcance é projetado para o
limite alcançável. Portanto, uma mão ou pé pode parar antes do volante,
alavanca ou pedal se a configuração exigir um membro mais longo.

Mantém-se uma pequena dobra para evitar o bloqueio/inversão da articulação.
Nas pernas, Leg extension permite reduzir a dobra mínima de 12° para 2°,
sem alongar os ossos. A preferência do joelho/cotovelo da pose anterior
determina o plano da dobra. Pontos muito próximos da raiz também são
limitados para evitar colapsos ou divisões por zero.

Os dedos acompanham o punho com uma translação rígida, mantendo sua pose e
o Twist salvo. A orientação da bota é preservada. Os valores de alcance e
erro de contato são atualizados no diagnóstico em vez de indicar contato
exato quando o membro foi limitado.

`test_reach_limits.py` verifica 36 combinações de escala e alcance, contatos
próximos/distantes, comprimento de todos os segmentos, posições fixas das
raízes, dedos/Twist, diagnósticos e retorno exato ao comportamento antigo
quando a opção está desligada. Os editores continuam salvando os alvos
solicitados, sem substituir essas posições pelo ponto limitado.

A aba Settings substitui o nome Debug. General e seus controles foram
movidos de Body para Settings; Configurations, Debug overlay e Current
values continuam como categorias da mesma aba. O identificador interno
`debug` é mantido para compatibilidade com Q/E e atalhos existentes.
