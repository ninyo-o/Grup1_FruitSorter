# Fruit Sorter

**Group:** Grup1
**GitHub:** https://github.com/ninyo-o/Grup1_FruitSorter

Fruit Sorter is a fruit sorting game for children aged 3–8. Fruits fall from the top of the screen and the player drags each one into its matching basket with the mouse. Rotten fruits go into the trash bin, and clicking a bee costs a life. The game has 10 normal levels and 1 bonus level.

## Group Members

| Name | Student No | Role |
|---|---|---|
| Buğrahan Aras | K20240249 | Project team |
| Buse Çelik | K20250527 | Project team |
| Hilal Yıldırım | K20250411 | Project team |
| Mine Tanrıverdi | K20240362 | Project management & control |

Course instructor: İdrissa Adamu

## Folder Structure

```
Grup1_FruitSorter/
├── README.md
├── Fruit_Sorter_Scratch_Game_sunum.pptx   # Presentation
├── Fruit_Sorter_Game_Document.docx        # Game document (rules, controls, roles)
└── Furit_Sorter/                          # Python game files
    ├── fruit_game.py                      # Main game file
    ├── levels.json                        # Level settings
    ├── assets/                            # Images and sounds
    ├── libs/                              # Bundled pygame-ce
    ├── install_pygame.py                  # Installs pygame if needed
    ├── unpack_assets.py                   # Unpacks assets.zip
    ├── selftest.py                        # Automated test bot
    └── README.txt
```

## How to Run

1. Open the `Furit_Sorter` folder in VS Code (File → Open Folder).
2. Open `fruit_game.py` and press the ▶ (Run Python File) button in the top right corner.
   To run it from the terminal:

   ```
   cd Furit_Sorter
   python fruit_game.py
   ```

3. If you see "pygame is not installed", run the command below once, then repeat step 2:

   ```
   python install_pygame.py
   ```

`fruit_game.py`, `levels.json` and `assets/` must stay in the same folder. Game progress is saved in `save.json`.

## Controls

- **Left click + drag:** Pick up a fruit and drop it into a basket or the bin
- **Click:** Collect power-ups (don't click the bees!)
- **ESC / P:** Pause the game
