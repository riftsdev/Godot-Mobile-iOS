# Godot Mobile iOS — 0.1 experimental (não oficial)

Base de engenharia para portar o editor original da Godot ao iPhone. Não é um editor funcional, nem um IPA. Godot 4.5-stable (MIT) é a base fixa inicial. O código original é baixado do repositório oficial no build. Nenhum código do Xogot é redistribuído.

## Compilar na nuvem
1. Abra [Actions](https://github.com/riftsdev/Godot-Mobile-iOS/actions).
2. Selecione iOS - experimento de port > Run workflow, selecione `editor`.
3. Baixe o artifact `ios-editor-diagnostico`, se disponível. Em caso de falha, envie o `build.log` para análise.
4. O alvo `template_debug` compila a engine de jogos, não o editor. Sucesso nele não comprova suporte ao editor.

O workflow não assina, não cria IPA, não publica releases e não altera Terra Brava. Verifique a franquia/cobrança do GitHub Actions antes de iniciar. Não são necessários certificados para esta etapa.

## Projeto de diagnóstico
`probe/project.godot` pode ser importado na Godot 4.5 no PC. Testa renderização 3D, FPS, toque e escrita local. Para testar no iPhone, futuramente exporte como jogo com templates oficiais e assinatura válida. Não é o port do editor. Ainda não executado.

## Próximos marcos
Consulte `docs/PORT.md`. Primeiro compilar o editor; depois empacotar e iniciar o gerenciador de projetos; finalmente testar edição e execução nativas.

## Referências oficiais
- https://github.com/godotengine/godot/tree/4.5-stable
- https://github.com/godotengine/godot/blob/4.5-stable/LICENSE.txt
- https://docs.godotengine.org/en/4.5/engine_details/development/compiling/compiling_for_ios.html
- https://github.com/godotengine/godot-proposals/issues/6990
- https://github.com/godotengine/godot-docs/issues/8365
