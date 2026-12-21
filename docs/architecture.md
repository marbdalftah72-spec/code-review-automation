# Architecture

Layers: models/config/validation at the core; lexer, AST, complexity,
security, style and duplication are independent analyzers producing
`Finding`s; the engine orchestrates them, enriches suggestions, scores
files, and hands `ProjectReport`s to reporting and persistence. The CLI
and API/WSGI layers are thin adapters over the same engine, so every
entry point behaves identically.

Data flow: source -> analyzers -> findings -> filter (config) ->
enrich (suggestions) -> FileReport -> ProjectReport -> render/store.
