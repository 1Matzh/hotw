# Teste manual — 0.1.0 beta

Hands on the Wheel, por **1Matzh**, adiciona mãos e braços animados ao motorista. A versão de referência instalada é BeamNG.drive 0.39.

## Instalação

Instale somente o ZIP em `mods`, com o jogo fechado. O pacote contém os padrões dos volantes; ajustes pessoais em `settings/hotw/wheels.json` têm prioridade e são preservados ao atualizar o ZIP.

Para desenvolvimento, `Source/tools/Build.ps1` gera `Dist/handsonthewheel.zip` a partir de `Source/mod/`. `Source/tools/Install.ps1` instala e verifica o hash, mantendo backups das versões anteriores em `Source/backups/`.

## Verificação da beta

1. Entre em Free Roam com um veículo e confirme que as mãos acompanham o volante. Teste giros para ambos os lados, câmera interna e externa, reset do veículo e troca de carro.
2. Saia do carro para caminhar: mãos e braços devem ficar ocultos. Entre novamente para restaurá-los.
3. Abra **Pausa → Mods → HOTW Settings**. A primeira aba deve ser **Body**, seguida por **Hands** e **Debug**. A câmera continua na posição escolhida pelo jogador.
4. Antes de ativar **Editing mode**, confirme que a grade e os controles de calibração estão cinza e não respondem. As opções de visibilidade e debug continuam independentes da edição.
5. Ative a edição junto da grade e observe a notificação **Loading, please wait...** enquanto a prévia é preparada. Posicione primeiro o motorista em **Body**, depois cada mão em **Hands**.
6. Com **Natural elbows** ativo, arraste **Elbow bend**. O valor deve mudar sem refazer a animação; **Save** fica bloqueado enquanto houver um valor não aplicado. Clique em **Apply**, aguarde o aviso de processamento e veja o novo resultado. Teste valores negativos para afastar os ombros e valores maiores para aproximá-los, respeitando o alcance dos braços e mantendo a pegada no volante.
7. Clique em **Cancel** para descartar as alterações e confira a posição anterior. Refaça um ajuste, aplique o cotovelo se necessário e use **Save**. Feche e reabra o menu: a configuração deve permanecer.
8. Em **Debug**, confira o status da configuração do volante equipado: padrão do mod, ajuste pessoal ou sem configuração. Volantes compartilhados entre veículos usam o mesmo perfil.
9. Ative **Motion Blur** com intensidade maior que zero em **Options → Graphics**. Com o motorista visível, deve aparecer uma notificação sugerindo desativar ou reduzir a intensidade no jogo. A notificação não deve se repetir continuamente ou a cada troca de carro/mapa. Com o efeito desativado ou com intensidade zero, não deve aparecer a notificação. As opções gráficas nunca são alteradas automaticamente pelo mod.
10. Confira o rodapé de apoio ao projeto e o botão **Copy link**, que copia `https://buymeacoffee.com/1matzh` sem abrir o navegador ou adicionar uma mensagem de confirmação.

## Diagnóstico

No console **GE Lua**, execute `extensions.hotw.diagnostics()`. O log usa o identificador `hotw`. Para tentar novamente após um erro corrigido, execute `extensions.hotw.reload()`.

Ao relatar um problema, informe o veículo, o volante equipado, a câmera e o ajuste usado. Capturas com o volante reto e girado ajudam a verificar o encaixe.

## Limitações

O motion blur pode borrar as mãos durante o movimento; a beta informa essa limitação, sem aplicar máscaras ou modificar o efeito. Volantes sem perfil precisam de calibração manual. VR, multiplayer e veículos de terceiros dependem de validação adicional.
