// What each tile of the style gallery stands for in the engine: the registry style (api/_lib/styles_registry.py) and the number of eyes the
// tile shows. This table is the ONLY link between the gallery's pictures (which have their own ids) and the registry: the name a tile prints, whether it
// can be bought and its price class all come from the registry through it (src/landing/tileState.ts), and the copy files hold no tile name.
// The page never decides by itself that a tile can be bought: a tile is "for sale now" only when the run-time catalogue (src/shared/catalogue.ts liveFor,
// what GET /api/checkout says at the owner's switch) lists this style as live for this count of eyes and ordering is open; every other tile is shown as
// Soon and carries no price, whatever its picture says (the picture is an example, the stage is the registry's).
//
// Where the picture's own id and the registry's name differ the table says which tile is which style (the registry's name is what the page prints):
//   duo_infinity, duo_infinity_bb    -> Collision Infinity (two eyes; the second shows the pair of two eye colours)
//   duo_kiss                         -> Kiss Collision
//   duo_clean                        -> Clean Infinity
//   fam_trio, fam_4                  -> Family Colours at three and four eyes (the Trio is its three-eye layout; the five and six eye tiles left on 2026-10-27:
//                                       no published eye of the owner's set without lid skin or lashes was left to draw them)
//   echo                             -> Iris Echo (2026-10-27, in Celestial Gold's place: the owner took Celestial Gold off)
//   (Clean Duo, two irises and one gold thread, left on 2027-01-02: the owner does not like its look; Clean Infinity is the pair without an effect)
//   duo_radiance                     -> Radiance Duo
//   fam_chain                        -> Infinity Chain at three eyes (2027-01-02)
//   fam_orbit, fam_circle, fam_radiance  -> Family Orbit, Light Circle and Radiance Family at four eyes
//   duo_nebula, duo_supernova, fam_nebula, fam_supernova  -> Nebula Duo, Supernova Duo, Nebula Family (five eyes since 2026-11-02: 3:2, its picture fills the tile; at six and over it draws on 1:1 and its sky would stop short of the tile's edges) and Supernova Family (four eyes); added 2026-10-27
//   duo_galaxy, fam_galaxy, fam_powder  -> Galaxy Duo, Galaxy Family (eight eyes) and Powder Family (six eyes), on black, so their 1:1 pictures sit in the tile without a seam; added 2026-11-02
// The Universe pair and the Universe family (held in the laboratory) have NO tile: the pictures the prototype had for them were designs the engine does not make, and a tile
// that says Soon promises its look (release review H-M3). When the engine draws them, add their tiles with pictures made by the engine.
// scripts/check_styles.mjs (item 15) keeps this table equal to the gallery: every tile has a row, every row names a style of the registry that takes
// this many eyes, and the price class of a one-eye tile is the registry's; scripts/check_landing_assets.mjs (the gate) renders every tile and refuses
// a name that is not the registry's and a tile that would promise what the catalogue does not sell.

export interface TileStyle {
  /** The registry id of the style. */
  id: string;
  /** The number of eyes the tile shows. */
  eyes: number;
}

export const TILE_STYLE: Readonly<Record<string, TileStyle>> = {
  radiance: { id: 'solo.radiance', eyes: 1 },
  supernova_one: { id: 'solo.supernova', eyes: 1 },
  nebula: { id: 'solo.nebula', eyes: 1 },
  halo: { id: 'solo.halo', eyes: 1 },
  sparks: { id: 'solo.sparks', eyes: 1 },
  aurora: { id: 'solo.aurora', eyes: 1 },
  galaxy: { id: 'solo.galaxy', eyes: 1 },
  powder: { id: 'solo.powder', eyes: 1 },
  universe: { id: 'solo.universe', eyes: 1 },
  echo: { id: 'solo.echo', eyes: 1 },
  splash: { id: 'solo.splash', eyes: 1 },
  clean: { id: 'solo.clean', eyes: 1 },
  duo_infinity: { id: 'duo.collision_infinity', eyes: 2 },
  duo_infinity_bb: { id: 'duo.collision_infinity', eyes: 2 },
  duo_kiss: { id: 'duo.kiss_collision', eyes: 2 },
  duo_clean: { id: 'duo.clean', eyes: 2 },
  duo_nebula: { id: 'duo.nebula', eyes: 2 },
  duo_supernova: { id: 'duo.supernova', eyes: 2 },
  fam_trio: { id: 'grp.collision', eyes: 3 },
  fam_4: { id: 'grp.collision', eyes: 4 },
  duo_radiance: { id: 'duo.radiance', eyes: 2 },
  fam_chain: { id: 'grp.chain', eyes: 3 },
  fam_orbit: { id: 'grp.orbit', eyes: 4 },
  fam_circle: { id: 'grp.light_circle', eyes: 4 },
  fam_radiance: { id: 'grp.radiance', eyes: 4 },
  fam_nebula: { id: 'grp.nebula', eyes: 5 },
  fam_supernova: { id: 'grp.supernova', eyes: 4 },
  duo_galaxy: { id: 'duo.galaxy', eyes: 2 },
  fam_galaxy: { id: 'grp.galaxy', eyes: 8 },
  fam_powder: { id: 'grp.powder', eyes: 6 },
};
