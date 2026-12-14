# Sources and acknowledgments

## Data

Cricsheet supplies the match archives under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). The project includes the [license](../data/ODC-LICENSE.txt) and [source hashes](../data/manifest.json). The transformations are specific to CricIQ. The five JSON archives cover [PSL](https://cricsheet.org/downloads/psl_json.zip), [IPL](https://cricsheet.org/downloads/ipl_json.zip), [BBL](https://cricsheet.org/downloads/bbl_json.zip), [men's T20Is](https://cricsheet.org/downloads/t20s_male_json.zip) and [men's ODIs](https://cricsheet.org/downloads/odis_male_json.zip).

The [PSL registration list](https://psl-t20.com/hbl-psl-players-registration-list/) supplies a historical player metadata supplement. Name and initial matching is limited to unique records with compatible national history or recent PSL appearances with exact names. Additional country mappings cover selected players who lack international history in the archive. Sources include the [Cricket Australia record of Melbourne Stars imports](https://www.cricket.com.au/news/3318210/melbourne-stars-history-of-bbl-imports-overseas-players-mens-big-bash-wright-pietersen-rauf-malinga) and [IPL profiles](https://www.iplt20.com/teams/royal-challengers-bengaluru/squad-details/20590). The source data does not establish complete season eligibility.

## Visual material

The [source manifest](sources.json) lists the local file, originating Wikipedia page and Wikimedia URL for each fetched asset. The [photo credits](credits.json) give the photographer or source institution, license, work title and a linked source file page. Photos are supplied as thumbnails and displayed in circular crops. The report reproduces the same application views.

Licenses include [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) and [Government Open Data License India](https://data.gov.in/government-open-data-license-india). Share-alike terms continue to apply to the relevant images. Public domain files are identified in the credits.

Team logos and marks remain with their respective rights holders. This independent academic project includes the Pakistan and India crests documented in the credits. The source edition uses flags or initials for other teams. The project has no official affiliation with the teams.

The stadium is generated artwork. Its [generation prompt](Artwork.md) is included. The CricIQ ball mark is a custom SVG. Flag icons, Inter and Barlow Condensed include their respective [flag](flags-license.txt), [Inter](inter-license.txt) and [Barlow](barlow-license.txt) licenses. Swagger UI includes its license in `public/api-docs`. The build copies the flags and Swagger UI from the locked npm packages using `scripts/local-assets.mjs`. React, Lucide, Framer Motion, Recharts, Vite and Tailwind versions are recorded in the npm lockfile.

