"""Readable English/romanized aliases for JP ROM IDs, never ROM text patches.

IDs are bound to the local JP native-name inventory, not US library numbering.
English spellings are display aliases (some use expanded JP names), not a claim
that all aliases exactly match the US ROM's abbreviated strings.
References checked: https://gamefaqs.gamespot.com/ds/946070-mega-man-star-force-3-black-ace/cheats
https://mmhp.net/GameHints/MMSF3-Data.html
https://note.com/t0tor0_ex/n/nd3fabd29eea2?hl=en
"""

NAMES={
    1:'Cannon',2:'Plus Cannon',3:'Heavy Cannon',4:'Plasma Gun',8:'Mini Grenade',
    18:'Panic Cloud',19:'Sword',20:'Wide Sword',21:'Long Sword',22:'Great Axe',
    26:'White Meteor',27:'Silver Meteor',28:'Black Ink',29:'Double Eater',
    117:'Typhoon Dance',118:'Tornado Dance',119:'Double Stone',120:'Bomblyzer',
    121:'Divide Line',122:'Panel Format',123:'Flame Axe',124:'Mega Crusher',125:'Gravity Plus',
    134:'Barrier',135:'Super Barrier',136:'Aura',137:'Invisible',138:'Whistle',
    139:'Spirit Fury',140:'Anti Sword / Shirahadori',141:'Poison Apple',142:'Double Cross / Betrayal',
    143:'Giga Mine',144:'Grass Stage',145:'Ice Stage',146:'Paralyze Stage',147:'Holy Panel',
    148:'Attack Panel',149:'Paralyze Plus',150:'Attack +10',
    196:'Wing Blade',197:'Darkness Hole',198:'Thousand Kick',199:'Break Count Bomb',200:'Mu Barrier / Mu Rejection',
    201:'G Meteor Laser',202:'Destroy Missile',203:'Buster Max',204:'Ox Tackle',205:"Mirror's Edge / Doppel Mirror",
    206:'Meteor of Crimson / Crimson Dragon',207:'Acid Illegal / Acid Ace Black',229:'Jungle Storm',230:'Snow Storm',231:'Poison Storm',
    232:'Heat Grenade',233:'Green Grenade',234:'Ice Grenade',235:'Radar Missile',
    236:'Stun Knuckle',237:'Poison Knuckle',238:'Freeze Knuckle',239:'Elec Slash',240:'Wood Slash',241:'Fire Slash',
    242:'Break Saber',243:'Green Ink',244:'Blue Ink',245:'Purple Ink',249:'Destroy Upper',250:'Warrior Blood',
    251:'Muramasa Blade',252:'Extinction Meteor / Zetsumetsu Meteor',253:'All Poison',
    254:'Fire +30',255:'Aqua +30',256:'Elec +30',257:'Wood +30',
    267:'Quick Gauge',268:'Normal Gauge',269:'Heavy Gauge',270:'Card Revive / Undead Rebirth',271:'Mega Boost / Warlock Boost',
    272:'Impact Cannon',273:'Plasma Gun X',274:'Air Spread X',275:'Big Grenade',
    276:'Drill Arm X',277:'Beast Swing X',278:'Windy Attack X',279:'Giant Axe',280:'Synchro Hook X',281:'Platinum Meteor',
    387:'Pegasus Magic GX',388:'Leo Kingdom GX',389:'Dragon Sky GX',390:'Gorgon Eye',391:'Gemini Thunder',
    392:'Rogue Break / Burai Break',393:'Avalanche Drum / Nadare Daiko',394:'Flying Impact',
    395:'Torrent Wave / Gekiryu Wave',396:'Light of Saint',397:'Pain Hell Flame',
    398:'Blank Card',399:'Custom Card',
}
SERIES={5:'Air Spread',9:'Drill Arm',12:'Beast Swing',15:'Windy Attack',23:'Synchro Hook',
    30:'Ground Wave',33:'Jet Attack',36:'Hammer Weapon',39:'Smile Coin',42:'Heavy Dawn',45:'Count Bomb',
    48:'Heat Upper',51:'Machine Flame',54:'Anger Fire',57:'Wide Wave',60:'Bubble Hook',63:'Shark Cutter',
    66:'Ice Spinning',69:'Stealth Laser',72:'Mummy Hand',75:'Inazuma Head',78:'Flash Spear',81:'Dummy Spider',
    84:'Shuri Shuriken',87:'Powder Shot',90:'Rolling Nuts',93:'Giza Wheel',96:'Edogiri Blade',99:'Skull Arrow',
    102:'Mad Vulcan',105:'Mu Technology',108:'Noised Wizard',111:'Heal Wizard',114:'Black Hole',
    208:'Death Scythe',211:'Daba Flame',214:'Kilo Bomb',217:'Snow Ball',220:'Piranha Kiss',
    223:'Kogarashi',226:'Kesaran Pasaran',246:'Vulcan Seed',258:'Thunder of Earth',261:'Sword Fighter',264:'Dancing Blade'}
for start,name in SERIES.items():
    for rank in range(3):NAMES[start+rank]=f'{name} {rank+1}'
for card,amount in zip(range(126,134),(10,30,50,80,120,150,200,300)):NAMES[card]=f'Recover {amount}'
MEGA={151:'Spade Magnes',154:'Diamond Ice / Dia Iceburn',157:'Club Strong',160:'Queen Virgo',163:'Jack Corvus',
    166:'Dread Joker / Grave Joker',169:'Acid Ace',172:'Taurus Fire / Ox Fire',175:'Cygnus Wing',
    178:'Wolf Woods / Wolf Forest',181:'Dark Phantom / Phantom Black',184:'Rogue / Burai',
    187:'Moon Destroyer / Moon Disaster',190:'Apollo Flame',193:'Sirius',
    324:'Yeti Blizzard',327:'Brachio Wave',330:'Condor Geograph',333:'Queen Ophiuca / Ophiuca Queen',336:'Gemini Spark',
    339:'Cancer Bubble',342:'General Auriga / Origa General',345:'Libra Scales / Libra Balance',
    348:'Crown Thunder',351:'Axis Jet',354:'Break Ice Hammer',357:'Strong Swing'}
# IDs324..332 contain Yeti/Brachio/Condor variants.
for start,name in MEGA.items():
    for rank in range(3):NAMES[start+rank]=name+('' if rank==0 else f' V{rank+1}')
X_BASES=[30,33,36,39,42,45,48,51,54,57,60,63,66,69,72,75,78,81,84,87,90,93,96,99,102,105,108,111,114,
    208,211,214,217,220,223,226,246,258,261,264]
for index,base in enumerate(X_BASES):NAMES[282+index+(1 if index>=29 else 0)]=SERIES[base]+' X'
NAMES[311]='Hurricane Dance';NAMES[323]='Break Saber X'
MEGA_X=[151,154,157,160,163,166,169,172,175,178,181,184,187,190,193,324,327,330,333,336,339,342,345,348,351,354,357]
for card,base in enumerate(MEGA_X,360):NAMES[card]=MEGA[base]+' X'
for card in range(400,407):NAMES[card]='Experimental Custom Card'
for card,rank in [(96,'1'),(97,'2'),(98,'3'),(304,'X')]:
    NAMES[card]=f'Bushido Blade {rank} / Edogiri Blade {rank}'
for card,rank in [(93,'1'),(94,'2'),(95,'3'),(303,'X')]:
    NAMES[card]=f'Buzz Saw {rank} / Giza Wheel {rank}'


def english_name(card_id):return NAMES.get(int(card_id),'Unknown Card')
def card_label(card_id):return f'{int(card_id):03d} — {english_name(card_id)}'
