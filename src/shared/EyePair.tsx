import React from 'react';
import { ArrowRight } from 'lucide-react';

// The phone photo and the artwork made from it, ONE real eye (2026-12-02, the owner: the first screen of /try and /gift must show what one gets; 64 visitors of the
// advertisements opened /try and 14 reached an artwork). The photo is the crop the landing and the gift page show (the landing's ui/before-phone-crop-315), the artwork
// the landing's art/radiance_own of that same eye. The 480 px file keeps its content hash in its name: suites/ts/first_screen.test.ts holds it equal to the landing's.
export const PAIR_PHOTO = '/assets/atelier/gift-eye-315.webp';
export const PAIR_ART = '/assets/landing/art/radiance_own_480.f17fc242f5.webp';

/** The gold arrow from the photo to the artwork, over the photo's corner or edge (the caller places it). */
export const PairArrow: React.FC<{ className: string }> = ({ className }) => (
  <ArrowRight aria-hidden="true" className={`absolute w-8 h-8 p-1.5 rounded-full bg-gold text-black ${className}`} />
);

/** Side by side, the artwork the larger one, a word under each: the first screen of /try. */
export const EyePair: React.FC<{ photo: string; art: string; style?: React.CSSProperties }> = ({ photo, art, style }) => (
  <div data-testid="eye-pair" className="mx-auto grid grid-cols-[2fr_3fr] items-center gap-3 text-center text-[11px] text-zinc-300" style={style}>
    <figure className="relative">
      <img src={PAIR_PHOTO} width={315} height={315} alt="" className="w-full h-auto rounded-xl border border-white/10" />
      <figcaption className="mt-1">{photo}</figcaption>
      <PairArrow className="top-1/2 -mt-6 -right-[22px]" />
    </figure>
    <figure>
      <img src={PAIR_ART} width={480} height={480} alt="" className="w-full h-auto rounded-xl border border-gold/40" />
      <figcaption className="mt-1">{art}</figcaption>
    </figure>
  </div>
);
