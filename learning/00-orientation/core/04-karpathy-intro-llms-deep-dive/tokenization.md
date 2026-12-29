https://www.youtube.com/watch?v=7xTGNNLPyMI&t=83s

# PRETRAINING:
#### STEP 2
We want a large diversity with high quality documents and many of them.
![img_2.png](img_2.png)

# Tokenization

Tokenization is how models break text into smaller pieces (tokens) before processing it. Instead of storing raw words, the model converts them into IDs that represent repeating patterns.

A popular technique for this is Byte Pair Encoding (BPE).

NN are fed with 1 dimensional sequence of symbols and they want a finite set of symbols that are possible. Tod od that, we have to decide what a symbol is in order to represent our data as a one-dimensional sequence of those symbols.

- We have 1 dimensional sequence of text: "The brown fox jumped over the fence"
- We take this text and convert it into utf8. This is the underlining representation of text in binary: 0101010001101000011001010010000001100010011100100110111101110111011011100010000001100110011011110111100000100000011010100111010101101101011100000110010101100100001000000110111101110110011001010111001000100000011101000110100001100101001000000110011001100101011011100110001101100101
- Based on that, we don't want two symbols(0,1) in long distances (00110011001101110101). We want more symbols 0...255 on short distances andto do:
- We group each 8 bits into a sequence of bytes pairs ->  84 257 98 114 111 119 110 258 111 120 32 106 117 109 112 101 100 32 111 118 101 114 32 116 257 101 110 99 101
