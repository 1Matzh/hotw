# Proteção de motion blur — 0.4.0 beta

Integração autorizada do `PMDepthMask_V025_HOTW_GROUND_CUTOFF.zip`, em 21/10/2026.
O código original foi fornecido na instalação local pelo autor do HOTW após obter
permissão do desenvolvedor. A atribuição acompanha o ZIP em
`hotw/third-party-notices.txt` e nos arquivos adaptados.

O HOTW captura o backbuffer antes do efeito nativo, produz uma máscara de
profundidade e restaura a imagem limpa depois do motion blur. Mantém a expansão
na direção do movimento, suavização de bordas e exclusão do chão do V025.
O efeito continua aplicado normalmente ao restante da imagem. Nenhuma opção
gráfica do jogador é alterada. O aviso antigo foi retirado.

A máscara considera somente `hotwRigActor` e `hotwFullBodyDriver`, usando os
bounds nativos dos personagens. Não percorre a cena, não procura veículos de
outros mods e não importa GUI nem dependências EnvTraffic. Os três passes só
ficam habilitados enquanto há personagem visível e motion blur nativo ativo.
Os recursos são reutilizados e removidos ao sair do mapa/descarregar a extensão.
Consultas da superfície são limitadas a quatro amostras por atualização,
reutilizadas por 0,125 s ou até o personagem se deslocar 0,75 m.

Trata-se da máscara aproximada de profundidade do V025, não de vetores de
velocidade reais da malha nem de um buffer exato de identificação do personagem.
Objetos com profundidade sobreposta dentro dos bounds podem compartilhar a
restauração. Mudanças na ordem do postprocessamento são acompanhadas sem alterar
o efeito nativo. VR, múltiplas views e outros renderizadores exigem validação
específica. A integração nativa de teste isola o ZIP original e o restaura depois.

# Rotação da pegada

As novas edições usam `gripRotation = [pitch, twist, yaw]`, em graus, sem converter
os valores de volta de matrizes para Euler. Isso evita o salto em ±90°. A ordem
é yaw → pitch → twist no referencial da pegada. A posição continua no referencial
da cabine e independe de Body. A antiga `rotation` é preservada como base nas
configurações já existentes; salvar continua separado por malha da alavanca e mão.
Reset remove tanto a base antiga como os novos ajustes.

O antebraço acompanha a torção axial, mantendo a direção cotovelo–punho. O helper
do punho acompanha o antebraço em posição, e a mão em orientação; os dedos
mantêm a animação original e o contato da palma é preservado durante a edição.

# Validação

`Source/experiments/hand-anchor-0.4.0-motion-mask-final-20261021-231440/result.json`:
teste no BeamNG 0.40 aprovado sem o ZIP original carregado. Comparação de
capturas do Scintilla a aproximadamente 106 km/h, intensidade de blur 1,5:
mãos borradas sem proteção, detalhes da luva recuperados com proteção e cenário
ainda com blur. A referência com blur desligado e as saídas dos shaders foram
conferidas visualmente; não houve saída de fallback no teste final.

No ETK sequencial, poses de twist ±120° mantiveram o contato da palma, com erro
inferior a 0,0001 m. A interface real passou pelas duas direções em ±90° e até
±178° (passos de 2° do slider), salvamento, cancelamento, navegação e Debug.
Nove regressões locais aprovadas incluem 362 poses de twist entre ±180° nas
duas mãos, controles Vue reais, persistência dos dois referenciais, independência
de Body e ciclo de vida da máscara. Os arquivos e settings do jogador foram
restaurados pelo harness antes da instalação do ZIP final.
