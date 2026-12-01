# Godot Mobile iOS

Port experimental **não oficial** do editor original Godot 4.5-stable para iOS, desenvolvido por riftsdev.

[**Página de downloads**](https://riftsdev.github.io/Godot-Mobile-iOS/) · [Releases públicas](https://github.com/riftsdev/Godot-Mobile-iOS/releases) · [Reportar problema](https://github.com/riftsdev/Godot-Mobile-iOS/issues)

## Evolution 0.5 experimental

A branch de desenvolvimento integra a execução Web na aba Jogo e a abertura direta de projetos de Documentos. A troca entre editores nativos abertos segue pendente. [Uso, testes e limites da 0.5](docs/EVOLUTION-0.5.md) · [Build ARM64](https://github.com/riftsdev/Godot-Mobile-iOS/actions/runs/46624357108)

## Download e instalação

Baixe um IPA das Releases públicas, quando disponíveis. Todas as releases são experimentais, não são distribuídas pela App Store e exigem assinatura válida, por exemplo com AltStore Classic. Faça backup dos seus projetos antes de atualizar.

- [Build 0.3 experimental #13 (artefato)](https://github.com/riftsdev/Godot-Mobile-iOS/actions/runs/46258049991) — compilação e empacotamento confirmados, prévia sem scripts e importação a validar.
- [Build 0.1 #11 (artefato)](https://github.com/riftsdev/Godot-Mobile-iOS/actions/runs/46176363905) — editor e Play com reinicialização manual testados em iPhone 13.

Artefatos do Actions exigem login e expiram. Releases públicas permitem baixar sem login. iOS 15+ é o mínimo declarado no pacote, não uma garantia de compatibilidade. iPad e outros aparelhos ainda não foram validados.

## Estado do projeto

O gerenciador de projetos, editor 3D e execução nativa com reinicialização manual foram testados no iPhone 13. Game Mode foi observado ativo. Uma cena simples executou a 58,55 FPS. Não é um resultado garantido para cenas complexas. A prévia sem reinicialização ainda é experimental e limitada a cenas sem scripts. A 0.3.1 com prévia na aba Jogo e atalhos ainda não foi validada.

## Compilar na nuvem

1. Abra [Actions](https://github.com/riftsdev/Godot-Mobile-iOS/actions/workflows/ios.yml) e escolha Run workflow → editor.
2. Após sucesso, copie o ID da compilação e use [empacotar editor](https://github.com/riftsdev/Godot-Mobile-iOS/actions/workflows/package-editor.yml).
3. O IPA fica em Godot-Mobile-iOS-unsigned. O workflow de Release pública publica uma pré-release após empacotamento bem-sucedido na main. Para um empacotamento já concluído, execute manualmente [publicar Release pública](https://github.com/riftsdev/Godot-Mobile-iOS/actions/workflows/release-ios.yml) com o ID do empacotamento.
4. O alvo template_debug é apenas runtime, não o editor. Verifique a franquia/cobrança do GitHub Actions.

## Site

O site está em docs/index.html. Para habilitá-lo, use Settings → Pages → Deploy from a branch → main → /docs. A lista de IPAs é carregada das Releases públicas, sem inventar links de download.

## Código e licenças

A fonte original é baixada do repositório oficial Godot no build. Nenhum código do Xogot é redistribuído. Consulte [Godot 4.5-stable](https://github.com/godotengine/godot/tree/4.5-stable), [licença MIT da Godot](https://github.com/godotengine/godot/blob/4.5-stable/LICENSE.txt), [documentação de compilação iOS](https://docs.godotengine.org/en/4.5/engine_details/development/compiling/compiling_for_ios.html) e [notas do port](docs/PORT.md). Não afiliado à Godot Foundation.
