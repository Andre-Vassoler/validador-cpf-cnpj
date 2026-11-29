# language: pt
Funcionalidade: Validar CPF e CNPJ
  Para não cadastrar documentos errados
  Como quem preenche um cadastro
  Eu quero saber se o CPF ou o CNPJ é válido e, se não for, por quê

  Esquema do Cenário: Aceitar documentos válidos
    Dado que informo o <tipo> "<numero>"
    Quando eu valido o documento
    Então o documento é aceito

    Exemplos:
      | tipo | numero             |
      | CPF  | 529.982.247-25     |
      | CPF  | 52998224725        |
      | CNPJ | 11.222.333/0001-81 |
      | CNPJ | 12.ABC.345/01DE-35 |
      | CNPJ | 12.abc.345/01de-35 |

  Esquema do Cenário: Recusar dígito verificador errado
    Dado que informo o <tipo> "<numero>"
    Quando eu valido o documento
    Então o documento é recusado
    E o motivo informado menciona "não conferem"

    Exemplos:
      | tipo | numero             |
      | CPF  | 529.982.247-26     |
      | CNPJ | 12.ABC.345/01DE-36 |

  Esquema do Cenário: Recusar todos os caracteres iguais
    Dado que informo o <tipo> "<numero>"
    Quando eu valido o documento
    Então o documento é recusado
    E o motivo informado menciona "iguais"

    Exemplos:
      | tipo | numero             |
      | CPF  | 111.111.111-11     |
      | CNPJ | 77.777.777/7777-77 |

  Esquema do Cenário: Recusar tamanho errado
    Dado que informo o <tipo> "<numero>"
    Quando eu valido o documento
    Então o documento é recusado
    E o motivo informado menciona "<motivo>"

    Exemplos:
      | tipo | numero        | motivo        |
      | CPF  | 5299822472    | 11 dígitos    |
      | CNPJ | 1122233300018 | 14 caracteres |

  Cenário: Recusar CPF com letras
    Dado que informo o CPF "529.982.247-2A"
    Quando eu valido o documento
    Então o documento é recusado
    E o motivo informado menciona "só pode ter números"

  Cenário: Recusar letra no dígito verificador do CNPJ
    Dado que informo o CNPJ "12ABC34501DEA5"
    Quando eu valido o documento
    Então o documento é recusado
    E o motivo informado menciona "sempre números"

  Cenário: Mostrar a conta do CPF de exemplo
    Dado que informo o CPF "529.982.247-25"
    Quando eu valido o documento
    Então a soma do primeiro dígito é 295 e o dígito calculado é 2
    E a soma do segundo dígito é 347 e o dígito calculado é 5

  Cenário: Mostrar a conta do CNPJ com letras da Receita
    Dado que informo o CNPJ "12.ABC.345/01DE-35"
    Quando eu valido o documento
    Então a soma do primeiro dígito é 459 e o dígito calculado é 3

  Cenário: Colocar a pontuação em um CNPJ com letras
    Dado que informo o CNPJ "12abc34501de35"
    Quando eu peço para formatar
    Então o resultado é "12.ABC.345/01DE-35"

  Cenário: Gerar um CPF para testes
    Quando eu peço um CPF gerado
    Então o número gerado é aceito pelo validador

  Cenário: Gerar um CNPJ com letras para testes
    Quando eu peço um CNPJ com letras gerado
    Então o número gerado é aceito pelo validador
    E o número gerado tem pelo menos uma letra
