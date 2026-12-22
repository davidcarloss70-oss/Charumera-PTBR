# Charumera em português brasileiro

Tradução em desenvolvimento de *Charumera* (PlayStation, edição japonesa SLPS-02415), o jogo do carrinho de lámen. Projeto de [davidcarloss70-oss](https://github.com/davidcarloss70-oss), com tradução, programação e testes assistidos por IA (Claude).

![Telas traduzidas](Testes/imagens.png)

![Falas e menus](Testes/traducao.png)

## Como jogar

1. Use uma cópia limpa do BIN japonês. Confira o SHA-256, `0dee5c48aa9ab3a45986a53916570ba4ba15edea366d61260373ae18576614e2`.
2. Aplique [o patch PPF3](Patches/Charumera-PTBR.ppf) uma única vez à cópia do BIN.
3. Abra pelo CUE e inicie uma nova partida. Estados salvos do emulador feitos antes do patch ainda mostram a versão antiga.

O repositório não contém a ROM nem o BIN traduzido.

## O que está em português

- Falas das cenas, menus, mensagens, comentários dos clientes e telas do cartão de memória (8.641 textos inseridos, contando repetições).
- Nomes e descrições dos ingredientes.
- Imagens: título, botões, menus, abas, teclado de nomes, mapa, placas das ruas e a faixa de parabéns.

O nome padrão da casa é "Joia". O letreiro grande usa outra fonte, que aceita quatro letras nesse espaço.

## Testes e pendências

Testado no emulador PCSX ReARMed **apenas no começo do jogo**: abertura, nomeação da casa, venda no carrinho, comandos, receitas, mapa e gravação no cartão. Não houve campanha completa nem teste em console real. Podem aparecer quebras de linha ruins em telas não vistas.

Ainda em japonês:

- a arte em pincel da subida de posto;
- o balão "おいしい";
- o contador de tigelas (万 e 食);
- os letreiros pintados nos cenários e o logotipo;
- os caracteres do teclado de nomes. A aba A–Z serve para digitar; as páginas de kanji mostram pedaços de letras, porque o espaço delas guarda os acentos.

Os nomes dos créditos foram passados para letras latinas pela leitura mais provável.

## Recompilar

Requer Windows (usa a fonte Arial Narrow Bold), Python 3.11 ou mais novo e Pillow. Coloque o BIN japonês e o CUE em `ROM/` e execute na raiz:

```
python Ferramentas/extrair.py
python Ferramentas/compilar.py
```

`extrair.py` gera `Textos/original.json`, o roteiro japonês que não é distribuído. `compilar.py` cria `Edicoes/Charumera-PTBR.bin` e `Patches/Charumera-PTBR.ppf`, recalcula a correção de erros dos setores alterados e confere que o patch reconstrói o BIN. Copie o CUE para `Edicoes/`, trocando o nome do arquivo para `Charumera-PTBR.bin`.

| Arquivo | Conteúdo |
| --- | --- |
| `Textos/pt/*.txt` | traduções, no formato `número texto`; `\|` força quebra de linha |
| `Textos/exe.txt` | textos do programa principal, por posição |
| `Ferramentas/fonte.py` | fonte estreita com acentos (duas letras por caractere japonês) |
| `Ferramentas/imagens.py` | redesenho das imagens |
| `Ferramentas/lote.py` | lista textos ainda sem tradução |
