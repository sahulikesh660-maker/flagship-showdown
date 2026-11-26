# Asset manifest — v3 style-sampled edition

All imagery is official manufacturer artwork used for editorial illustration. Copyright
remains with Apple Inc. and Samsung. No image is presented as a camera sample or an
independent test. Every image was opened and checked before compositing.

## Apple — iPhone 18 Pro Max

| Local file | Source URL | Native size |
| --- | --- | --- |
| `assets/img/apple_frontback.png` | https://www.apple.com/v/iphone-18-pro/e/images/overview/contrast/iphone_18_pro_alt__gcw09g1aoqie_large_2x.jpg | 744×668 → cutout 449×601 |
| `assets/img/apple_silver.png` (reference) | https://www.apple.com/v/iphone-18-pro/e/images/overview/product-viewer/color_silver__c0oudn0fzw4m_large_2x.jpg | 2880×1520 → cutout 960×1367 |

## Samsung — Galaxy S26 Ultra

| Local file | Source URL | Native size |
| --- | --- | --- |
| `assets/img/sam_cobalt.png` | https://images.samsung.com/in/smartphones/galaxy-s26-ultra/images/galaxy-s26-ultra-features-colors-cobalt-violet.jpg | 496×538 → cutout 446×503 |
| `assets/img/sam_front.png` | derived from the same official cobalt-violet render (front crop) | 250×493 |
| `assets/img/sam_camera.jpg` | https://images.samsung.com/in/smartphones/galaxy-s26-ultra/images/galaxy-s26-ultra-features-camera-spec-start.jpg | 1920×667 |
| `assets/img/sam_chip.jpg` | https://images.samsung.com/in/smartphones/galaxy-s26-ultra/images/galaxy-s26-ultra-features-ap-a-start.jpg | 1920×623 |
| `assets/img/sam_battery.jpg` | https://images.samsung.com/in/smartphones/galaxy-s26-ultra/images/galaxy-s26-ultra-features-battery.jpg | 566×370 |

Source pages: `https://www.samsung.com/in/smartphones/galaxy-s26-ultra/` and `.../specs/`
(both HTTP 200, checked 26 Nov 2026). The black background of the Samsung product render
was keyed to alpha locally; no element of the phone was repainted.

## Audio

Music bed and all SFX are reused from `../media-staging/` with the same licences documented
in `../media-manifest.md`. The film is music-led with no voiceover. Mixed to roughly
−14 LUFS with a true peak below −1 dBTP.

## Fonts

Inter (Light / Regular / Medium) and Noto Sans Devanagari, both SIL Open Font License,
bundled in `assets/fonts/`.
