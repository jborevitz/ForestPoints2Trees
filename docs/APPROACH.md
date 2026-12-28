# The approach: from drone photos to tree growth, water and logs

**Species come first**, because we expect snow gum, candlebark and ribbon gum to flush new leaves, peel bark and use water differently. Then every flight in 2027 measures the same trees, the water model says what each tree could drink, and the tree model turns that into expected growth. The gap between seen and expected tunes the model and shows what the logs do.

Site: 845 Avonside (Ribbon Oaks), NSW. This is a plan, not a set of results.

```mermaid
flowchart LR
    lidar["2018 LiDAR: ground shape<br/>and 3,027 numbered crowns"]:::have
    repeat["Repeat the same routes<br/>through 2027"]:::field
    circle["Circle each major tree: exact 3D<br/>shape to compare later flights with"]:::field
    align["Line up every flight,<br/>so a tree keeps one ID"]:::build
    crowns["Photo set for each crown,<br/>from several sides"]:::build
    sat["Satellite colour: season, stress<br/>and microclimate, not species"]:::have
    walk["Close photos and a walk to<br/>named trees: bark, stem, leaves"]:::field
    species["<b>Species of each crown</b>: snow gum,<br/>candlebark, ribbon gum"]:::build
    seen["<b>Seen</b>: height, crown,<br/>new leaves, bark peel, stress"]:::build

    weather["Daily weather, storm bursts,<br/>soils, LiDAR slopes"]:::have
    logs["Log lines: where, how big,<br/>and the date laid"]:::field
    rain["Rain soaks in, runs off,<br/>or is held by a log"]:::build
    probes["Soil water probes above<br/>and below a log line"]:::field
    terrasim["<b>TerraSim2</b>: soil water,<br/>groundwater, tree uptake"]:::have
    daesim["<b>DAESIM tree</b>: own traits per<br/>species, plus groundwater"]:::build
    compare["Seen against expected;<br/>the gap tunes the tree model"]:::build
    answer["<b>Do logs bring earlier<br/>or longer growth?</b>"]:::question

    lidar --> align
    repeat --> align
    circle --> align
    align --> crowns --> species --> seen --> compare
    sat --> seen
    walk --> species
    walk --> daesim
    weather --> rain --> terrasim --> daesim
    logs --> rain
    probes --> terrasim
    daesim <--> compare
    compare --> answer
    logs -->|"trees with and without logs"| answer

    classDef have fill:#cfe3ff,stroke:#2f6db5,color:#111
    classDef field fill:#fff0b3,stroke:#a88400,color:#111
    classDef build fill:#ffd9b8,stroke:#b8621b,color:#111
    classDef question fill:#c9efcf,stroke:#2c8a43,color:#111
```

**Blue:** have now. **Yellow:** collect outdoors. **Orange:** to build. **Green:** the question.

To test the logs, compare trees below them with trees that have none: same species, size and slope, photographed before the logs go in.

## Where the models live

- Crowns and satellite groups: [pylidarterrain](https://github.com/jborevitz/pylidarterrain)
- Tree growth: [DAESimTreeCell](https://github.com/jborevitz/DAESimTreeCell)
- Soil water and groundwater: [terrasim-avonside](https://github.com/jborevitz/terrasim-avonside), which runs on [TerraSim2](https://github.com/thestochasticman/TerraSim2)
- Soil water and infiltration: [pysoilwater](https://github.com/jborevitz/pysoilwater)
