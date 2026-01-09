"""
Demo fixtures for the cyborg detective investigating sabotaged algae farms.

This module provides rich, interconnected fictional data for demonstrating
the Memory Jar application's capabilities with a compelling narrative.
"""

from datetime import datetime, timedelta
from typing import List, Tuple
import random


def generate_cyborg_detective_notes() -> List[Tuple[str, datetime]]:
    """
    Generate ~150 field notes from a cyborg detective investigating algae farm sabotage.

    Returns:
        List of (note_text, timestamp) tuples spanning 2-3 months of investigation
    """

    # Base timestamp - start investigation 90 days ago
    base_date = datetime.utcnow() - timedelta(days=90)

    notes = []

    # Helper to add note with relative day offset and hour
    def add_note(text: str, day_offset: int, hour: int = None):
        if hour is None:
            hour = random.randint(6, 22)  # Random hour between 6am-10pm
        timestamp = base_date + timedelta(days=day_offset, hours=hour, minutes=random.randint(0, 59))
        notes.append((text, timestamp))

    # === WEEK 1: CASE OPENS - INITIAL INVESTIGATION ===

    add_note("""Called to Sector 7 Algae Farm at 0400 hours. Entire cultivation grid offline.
    Security footage shows nothing - just static during critical window. The vats are destroyed,
    contaminated with industrial solvent. Someone knew exactly how to bypass biolab protocols.
    My neural implant picking up trace electromagnetic signatures near the control room.""", 0, 4)

    add_note("""Met site manager Chen Li. She's shaken up. Says three weeks ago there was a
    similar incident at Meridian Farms upstate. Nobody connected the dots. This isn't random
    vandalism - this is coordinated. Corporate war? Environmental extremists? Too early to tell.""", 0, 10)

    add_note("""Examining contamination patterns. The solvent used is TK-47 industrial degreaser,
    restricted substance. My enhanced olfactory sensors detect it even at parts per billion.
    Only three suppliers in the region: Helios Chemical, Boreal Industries, and some outfit
    called Verdant Solutions.""", 0, 14)

    add_note("""Can't shake the feeling that my optical implants are glitching again. Seeing
    flickers at the edges of my vision. Dr. Reeves warned me this might happen - the organic-synthetic
    interface degrades faster under stress. Need to schedule maintenance but this case can't wait.""", 0, 22)

    add_note("""Cross-referencing Meridian Farms incident. Same MO: contamination during third shift,
    security systems disabled, minimal physical evidence. Local police called it eco-terrorism,
    filed under "unsolved." But Meridian produces high-protein algae strains for pharmaceutical use.
    Sector 7? Industrial-grade biofuel. Different products, same perpetrator.""", 1, 7)

    add_note("""Interview with night shift worker Marcus Webb. Nervous, defensive. Claims he was
    on routine patrol when alarms went off. Bio-readouts show elevated cortisol - he's lying or
    scared. Maybe both. Added to watchlist.""", 1, 11)

    add_note("""Traced TK-47 supply chain. Helios Chemical reports no missing inventory. Boreal
    Industries' records clean. But Verdant Solutions? No response to inquiries. Company registered
    two years ago, minimal digital footprint. Shell corporation? Running background on owner:
    Dr. Kenji Tanaka, former biotechnology researcher.""", 1, 16)

    add_note("""The smell of chlorophyll and chemicals everywhere. Sometimes I miss being fully
    human - having just five senses instead of seventeen. The enhanced perception is useful but
    overwhelming. I process data faster than most, but what good is speed without direction?""", 1, 20)

    # === WEEK 2: PATTERNS EMERGE ===

    add_note("""Visited Meridian Farms site. The facility manager Dr. Sarah Kim was cooperative.
    She mentioned a consultant who assessed their biosecurity two months before the attack -
    someone from Verdant Solutions. The plot thickens.""", 3, 9)

    add_note("""Found surveillance gap: Between 0230 and 0245 on incident night, all cameras in
    Sector 7 experienced synchronized failure. Not hacked - physically disabled via local junction
    box. Insider knowledge required. Cross-checking employee access logs.""", 3, 14)

    add_note("""Dr. Kenji Tanaka's background: Published researcher in algae bioengineering until
    six years ago. Worked for Atlas BioCorp developing military-grade bio-fuels. Abruptly resigned
    after classified project cancellation. Founded Verdant Solutions shortly after. Public statements
    criticize corporate algae farming as 'ecological disaster in slow motion'.""", 3, 19)

    add_note("""Coffee with Detective Rivera from City Precinct 12. She's investigating corporate
    espionage at several biotech firms. Mentions hearing rumors about a "green ghost" - saboteur
    targeting industrial biology operations. No proof, just whispers. But whispers add up.""", 4, 11)

    add_note("""My synthetic left eye needs recalibration. Depth perception drifting. Tech support
    appointment scheduled next Tuesday. Hate going there - the technicians look at me like I'm
    more machine than man. Maybe I am. The question keeps me up at night.""", 4, 22)

    add_note("""Financial analysis on Verdant Solutions: Minimal revenue, suspicious funding sources.
    Money flowing in from overseas accounts tied to environmental advocacy groups. Legal? Maybe.
    Ethical? Depends on your perspective. Following the money trail.""", 5, 10)

    add_note("""Interview with Marcus Webb follow-up. Brought him to station. After two hours,
    he cracked - admitted to receiving $5,000 to "look the other way" for fifteen minutes.
    Dead drop payment, no contact with employer. Described courier as "wearing one of those
    anti-surveillance hoods, real paranoid type." Webb's scared. So am I.""", 5, 15)

    # === WEEK 3: NEW INCIDENT ===

    add_note("""Third attack - Nova Cultivation Center hit last night. Same pattern. My neural
    link churning through data 24/7 now, barely sleeping. The implant doesn't let me rest like
    it used to. Processing, analyzing, predicting. But I still can't predict where they'll strike next.""", 8, 6)

    add_note("""Nova site inspection. This time they left a message - graffiti on the main tank:
    "NATURE WILL REMEMBER." Eco-terrorists confirmed. But sophisticated ones. They're not random
    vandals, they're making surgical strikes against the biotech supply chain.""", 8, 10)

    add_note("""Meeting with Atlas BioCorp security chief James Corrigan. Hostile, defensive.
    Refuses to discuss Tanaka's former classified project. "National security," he says. My
    neural sensors detect microexpressions indicating deception. He knows more than he's sharing.""", 8, 14)

    add_note("""Cross-checked Nova, Sector 7, and Meridian employee rosters. One name appears
    as "consultant" at all three: Dr. Eliza Park, listed as independent biosecurity auditor.
    No record of her before three years ago. Ghost identity? Running deeper background.""", 9, 11)

    add_note("""Found it: Dr. Eliza Park is Dr. Kenji Tanaka's research partner from Atlas BioCorp.
    They worked together on the classified algae project. Both resigned same day. Both founded
    Verdant Solutions. Connection confirmed. But why attack the facilities they audited?""", 9, 16)

    add_note("""Attempted to call Tanaka's registered office. Number disconnected. Visited physical
    address - abandoned warehouse in Industrial District 9. Found traces of lab equipment, biotech
    gear. They've been operating here recently. My enhanced olfactory picks up algae cultures,
    chemical traces. This is their base.""", 10, 13)

    add_note("""My hands shake sometimes now. Side effect of the cybernetic enhancements degrading.
    The organic-synthetic interface isn't perfect. Nothing human-made ever is. I signed up for this
    to be a better detective. But what's the cost of being better? What's left of the original me?""", 10, 22)

    # === WEEK 4-5: DEEPER INVESTIGATION ===

    add_note("""Obtained warrant for Tanaka and Park's financial records. Payments from European
    environmental consortium "Green Horizon Coalition." They fund ecological resistance movements
    worldwide. Legal gray zone. But the money's there - half a million over eighteen months.""", 12, 9)

    add_note("""Interviewed former Atlas BioCorp researcher Dr. Mikhail Volkov. He worked with
    Tanaka and Park. Says their classified project was developing "aggressive" algae strains -
    ones that could outcompete and replace natural ecosystems. Military wanted weaponized
    ecological disruption. Tanaka and Park opposed it, project got shut down anyway.""", 12, 14)

    add_note("""So here's the theory: Tanaka and Park believe corporate algae farming will
    eventually lead to ecological catastrophe. They're sabotaging facilities to slow industrial
    expansion. Misguided idealism or justified resistance? My job isn't to philosophize.
    My job is to catch them.""", 12, 19)

    add_note("""Stakeout at Nova Cultivation Center. Received tip about possible fourth attack.
    Three nights sitting in surveillance van, neural implant streaming security feeds directly
    to my visual cortex. It's efficient but nauseating. Human eyes weren't meant to see sixteen
    camera angles simultaneously.""", 15, 3)

    add_note("""No show at Nova. False alarm? Or did they know we were watching? Someone tipped
    them off. There's a leak somewhere - in the company, in the department, somewhere in this
    investigation. Can't trust anyone but myself. And lately, I'm not even sure about that.""", 17, 11)

    add_note("""Technical maintenance appointment. They recalibrated my optical implants, updated
    neural interface firmware. Dr. Reeves concerned about my stress levels. "Your biology is
    rejecting the enhancements," she said. I told her the case comes first. She didn't argue.
    She never does.""", 18, 15)

    add_note("""Found connection to Green Horizon Coalition: They're funding Tanaka and Park's
    new venture - "ecosystem restoration through controlled algae deployment." Public face is
    environmental repair. But the sabotage? That's the private war against corporate biotech.
    They're not just destroying - they're sending a message.""", 19, 10)

    add_note("""Interview with Chen Li follow-up. She mentioned something odd: Before the attack,
    someone accessed the Sector 7 cultivation database remotely. Downloaded proprietary strain
    data, growth parameters, everything. Corporate espionage angle opening up. Maybe this isn't
    just ideology - maybe it's theft.""", 19, 16)

    # === WEEK 6-7: BREAKTHROUGH ===

    add_note("""Breakthrough! Found Dr. Eliza Park's safe house in Riverside District. Empty,
    but recent activity. Equipment receipts, lab notes, maps of six more cultivation facilities.
    They're planning a coordinated strike. Timeline unclear but imminent. Need to move fast.""", 22, 8)

    add_note("""Lab notes mention something called "Project Chrysalis" - custom algae strain
    designed to remediate industrial contamination. It's brilliant work, actually. But the
    funding mechanism requires demonstrating corporate vulnerability. Hence the sabotage.
    Twisted logic.""", 22, 14)

    add_note("""Coordinating with Detective Rivera. She's tracking shipments of biotech equipment
    to rural location outside city limits. Former agricultural research station, now abandoned.
    Could be their operational base. Planning raid for tomorrow.""", 23, 18)

    add_note("""Can't sleep. Neural implant won't let me. It keeps processing, analyzing,
    connecting patterns even when I want to rest. The line between tool and master blurs.
    Am I using the technology or is it using me?""", 23, 23)

    add_note("""Raid on rural station successful but empty. They cleared out hours before we
    arrived. Someone definitely tipped them off. Found sophisticated lab setup - bioreactors,
    culture tanks, genetic sequencing equipment. They've been developing something here.
    Project Chrysalis samples recovered.""", 24, 6)

    add_note("""Analysis of Chrysalis samples: Engineered algae strain with enhanced remediation
    properties. Could actually clean up industrial waste sites. Nobel Prize-level work. But they're
    funding it through crimes. The greater good justifying the means? I've seen that rationalization
    destroy better people than Tanaka and Park.""", 24, 13)

    add_note("""Found encrypted communications in the lab. My neural decryption tools working
    overtime. Fragments mentioning "Phase Three" and "simultaneous action." They're planning
    something big. Multiple targets. Soon.""", 25, 11)

    add_note("""Meeting with James Corrigan again. This time he's cooperative - scared. Atlas
    BioCorp is target zero for Phase Three. They know something's coming. He finally admits:
    The classified algae project wasn't cancelled. It's operational. And Tanaka knows where it is.""", 25, 16)

    # === WEEK 8-9: CLOSING IN ===

    add_note("""Atlas BioCorp's classified facility is Deepwater Station - offshore platform
    fifty miles from coast. They're cultivating military-grade algae strains in ocean-based
    bioreactors. If Tanaka hits that, the environmental impact would be catastrophic. We need
    to stop them before they reach it.""", 28, 9)

    add_note("""Coast Guard alerted. Navy providing support. This has escalated beyond local
    investigation. Federal agents arriving tomorrow. Part of me is relieved - backup. Part of
    me is angry - this is my case. But ego doesn't matter. Stopping the attack matters.""", 28, 14)

    add_note("""Decrypted more communications. Phase Three is in 72 hours. Tanaka, Park, and
    team of six operatives will infiltrate Deepwater Station posing as inspection crew. They
    have inside help - someone at Atlas. Probably same person leaking to them all along.""", 29, 10)

    add_note("""Federal Agent Sarah Moss arrived with team. Sharp, efficient, doesn't trust me.
    "Cyborgs make me nervous," she said. I don't blame her. We make ourselves nervous. But we
    need to work together on this.""", 29, 15)

    add_note("""My implants are failing faster now. Visual glitches, processing delays. The
    stress is accelerating the degradation. Dr. Reeves says I need immediate surgery or risk
    permanent damage. But there's no time. The case has to come first.""", 30, 20)

    add_note("""Identified the mole: Marcus Webb's supervisor, Thomas Kaine. He's been feeding
    information to Tanaka and Park from the beginning. Former environmental activist, recruited
    them for access to security protocols. Arrested him tonight. He's not talking.""", 31, 11)

    add_note("""Kaine's apartment search revealed communications device, encrypted files. My
    neural decryption broke through - full details of Phase Three. They're not destroying
    Deepwater Station. They're going to steal the weaponized algae strains and release documentation.
    Whistleblowing with theft. Still illegal, but different.""", 31, 17)

    # === WEEK 10: CONFRONTATION ===

    add_note("""On helicopter to Deepwater Station. Federal team, Coast Guard, full tactical
    response. My neural implants are barely functioning but I'm going anyway. This ends today.
    One way or another.""", 34, 6)

    add_note("""Arrived at Deepwater. Tanaka and Park already here, disguised as inspectors.
    We're watching them, waiting for them to make their move. Moss wants to arrest immediately.
    I convinced her to wait - we need to catch them in the act, get the full conspiracy.""", 34, 9)

    add_note("""They've accessed the main cultivation vault. Federal team moving in. I'm with
    them. My enhanced senses picking up everything - heartbeats, electromagnetic signatures,
    heat patterns. But my optical implant is glitching badly. Half-blind going into confrontation.
    Perfect.""", 34, 11)

    add_note("""Confrontation in the vault. Tanaka and Park surrounded, their team captured.
    But Tanaka made his case - showed me the documentation of what Atlas has been developing.
    Aggressive algae strains that could devastate ocean ecosystems. He's not wrong about the danger.
    But he's wrong about the method.""", 34, 12)

    add_note("""Arrested Tanaka, Park, and their team. Recovered stolen data, Chrysalis samples.
    Federal prosecutors will handle the case now. Atlas BioCorp's classified project exposed -
    will face oversight review. Maybe something good comes from this mess. Maybe.""", 34, 15)

    add_note("""Debriefing with Moss. She grudgingly admitted I did good work. "For a cyborg,"
    she added. I didn't take offense. We're all prejudiced about something. At least she's honest.""", 34, 18)

    # === WEEK 11-12: AFTERMATH AND REFLECTION ===

    add_note("""Back in the city. Case closed. Tanaka and Park facing federal charges. Atlas
    BioCorp under investigation. Green Horizon Coalition distancing themselves. The algae farms
    can rebuild. The ecosystem might even be safer now. But I feel empty.""", 36, 10)

    add_note("""Surgery scheduled for next week. Dr. Reeves says they'll have to replace most
    of my neural interface. The old one is shot. More machine, less man. The Ship of Theseus
    problem: If you replace every part, are you still the same person? I don't know anymore.""", 37, 14)

    add_note("""Chen Li sent me a message thanking me. Sector 7 is back online. She invited me
    to visit when they're fully operational. I might go. It would be good to see something I
    helped protect thriving.""", 38, 16)

    add_note("""Reading Tanaka's research papers tonight. His work on ecosystem restoration is
    actually revolutionary. If he'd stayed within the law, he could have changed the world.
    Instead he'll spend years in prison. The road to hell, paved with good intentions.""", 39, 21)

    add_note("""Detective Rivera called. She's been promoted to task force on biotech crimes.
    Wants me to consult. I said yes. Maybe there's more work to be done in this space. Maybe
    this case was just the beginning.""", 40, 11)

    add_note("""Pre-surgery consultation. Dr. Reeves walked me through the procedure. New neural
    interface will be more stable, longer-lasting. But I'll lose some of the current configuration.
    Memories stored in the old hardware might not transfer cleanly. Who am I without my memories?""", 42, 15)

    add_note("""Visited the memorial for victims of corporate biotech accidents. Names etched
    in stone. People killed by progress, by innovation gone wrong. Tanaka probably stood here too,
    feeling the same anger. The difference is I channel it into law. He channeled it into crime.""", 43, 13)

    add_note("""Agent Moss shared final report. Green Horizon Coalition being investigated for
    funding illegal operations. Multiple arrests expected. The environmental movement will take
    a hit. More collateral damage. Nothing is ever clean in this work.""", 44, 10)

    add_note("""Marcus Webb reached out. He's cooperating with prosecutors, hoping for reduced
    sentence. Says he's sorry. I believe him. Fear makes people do stupid things. Greed too.
    The challenge is telling which one motivated someone.""", 45, 16)

    add_note("""Tried to sleep without neural assist tonight. Just my organic brain, natural
    rhythms. It felt alien. I've been enhanced so long, baseline humanity feels foreign. Is this
    what I sacrificed? The ability to just be human?""", 46, 23)

    # === SCATTERED NOTES FROM THROUGHOUT (Adding depth to relationships, locations, tech) ===

    add_note("""Site visit to Meridian Farms during reconstruction. The damage was extensive -
    entire cultivation grid had to be replaced. Insurance company rep present, suspicious of
    everything. Can't blame them. These attacks cost millions.""", 6, 11)

    add_note("""Helios Chemical's warehouse inspection. Legitimate operation, tight security.
    Their TK-47 inventory audits clean. But someone could have stolen from a client site.
    Following up on customer list.""", 7, 14)

    add_note("""Industrial District 9 is a wasteland of failed startups and abandoned factories.
    Perfect place for Verdant Solutions to hide. Lots of buildings, minimal oversight, homeless
    population who won't ask questions. Urban decay provides cover.""", 11, 13)

    add_note("""Boreal Industries CEO Robert Marchand agreed to interview. Defensive about
    his supply chain security. Claims every barrel of TK-47 is tracked from production to disposal.
    His bio-readouts suggest honesty, but corporations hide things reflexively.""", 13, 15)

    add_note("""The neural interface processes environmental data constantly - temperature,
    humidity, air quality, chemical composition. Right now it's telling me the coffee in this
    precinct break room is 93% synthetic compounds and 7% actual coffee. Not reassuring.""", 14, 16)

    add_note("""Riverside District surveillance footage shows Dr. Park entering the safe house
    eight times over three weeks. Always at night, always alone. Carrying equipment cases.
    Building something there. Lab? Weapons? Both?""", 20, 19)

    add_note("""The algae farms are strange places. Massive tanks of bubbling green culture,
    smelling like ocean and chemicals. Alien but beautiful. Each facility produces millions of
    gallons of biomass yearly. No wonder they're targets.""", 21, 11)

    add_note("""My synthetic arm has better grip strength than any human, can calculate trajectory
    with precision. But it doesn't feel. No warmth, no texture. I solve crimes but I've lost
    the sensation of simply touching the world.""", 26, 20)

    add_note("""Deepwater Station is an engineering marvel. Offshore platform supporting massive
    bioreactor arrays. The classified strains are cultivated in sealed deep-water tanks. If they
    leaked, the ocean ecosystem would face invasion.""", 33, 14)

    add_note("""James Corrigan's background: Former military, corporate security for fifteen years.
    Loyal to Atlas BioCorp but not blind. When I showed him evidence of what they're growing at
    Deepwater, he looked sick. Even corporate soldiers have limits.""", 27, 12)

    add_note("""Green Horizon Coalition's public face is clean - environmental activism,
    ecological restoration projects. But the money trail reveals darker operations. How much
    did they know about Tanaka's plans? That's for federal prosecutors to unravel.""", 32, 16)

    add_note("""Dr. Mikhail Volkov is haunted by his time at Atlas. He helped develop the
    weaponized algae, then saw the moral implications. Unlike Tanaka, he quit and went public.
    Legal whistleblowing. The right way. He lives in poverty now but sleeps at night.""", 35, 11)

    add_note("""Thomas Kaine's apartment was spartan - true believer lifestyle. Walls covered
    with environmental disaster news, corporate crime documentation. He saw himself as freedom
    fighter. The law sees him as accomplice to terrorism. Perspective is everything.""", 41, 13)

    add_note("""Nova Cultivation Center specializes in pharmaceutical-grade algae. Their products
    end up in cancer medications, nutritional supplements. When Tanaka hit them, he disrupted
    medical supply chains. The collateral damage of ideology.""", 16, 10)

    # Additional notes for richer ecosystem

    add_note("""Coffee with my partner from before the enhancements. She barely recognizes me now -
    not physically, but the way I process information, react to stimuli. "You're different," she said.
    I wanted to argue. I couldn't.""", 47, 19)

    add_note("""Found schematics of Sector 7's security system in Verdant Solutions' abandoned
    warehouse. Hand-drawn notes in margins - Park's handwriting. She's methodical, brilliant.
    Under different circumstances, we might have been colleagues.""", 48, 11)

    add_note("""The city looks different through enhanced eyes. I see in infrared, ultraviolet,
    electromagnetic spectrum. Beauty in wavelengths humans never evolved to perceive. But I miss
    seeing the world the way I used to. Simpler. Human.""", 49, 22)

    add_note("""Atlas BioCorp's PR department in damage control mode. Press releases about enhanced
    security, cooperation with authorities. Stock price took a hit. Shareholders care more about
    profits than ethics. No surprise there.""", 50, 14)

    add_note("""Dr. Sarah Kim from Meridian Farms called. She's testifying in the federal trial.
    Nervous but determined. "Someone has to speak up," she said. Courage comes in many forms.""", 51, 16)

    add_note("""Evidence locker inventory: 47 samples of contaminated algae, 23 data storage devices,
    8 containers of TK-47, schematics, maps, communications equipment. Each piece tells part of the
    story. Together, they tell the whole tragedy.""", 52, 10)

    add_note("""My old academy instructor sent a message: "Heard you closed the algae farm case.
    Knew you'd make a good detective." He taught me before the enhancements. I wonder if he'd
    still be proud, knowing what I've become.""", 53, 18)

    add_note("""Tanaka's lawyer is arguing necessity defense - claiming the sabotage prevented
    greater environmental harm. It's a long shot. The law doesn't usually accept vigilantism,
    even for noble causes. But juries are unpredictable.""", 54, 13)

    add_note("""Sector 7 reopening ceremony next week. Chen Li invited me to speak. I declined.
    This isn't about glory. It's about stopping people from breaking the law, no matter how
    righteous they think they are.""", 55, 15)

    add_note("""Reading through Park's journal entries recovered from the safe house. She wrote
    about watching the ocean die, ecosystems collapse. Her pain is real. Her methods were wrong.
    That's the tragedy - good people doing bad things.""", 56, 20)

    add_note("""The neural implant's emotion regulation subroutines keep trying to suppress my
    feelings about this case. But I override them. If I stop feeling, what's left? A machine
    that solves crimes but doesn't understand why they matter.""", 57, 23)

    add_note("""Federal trial begins in two months. I'll testify. Face Tanaka and Park in court.
    Part of me respects them. Part of me pities them. All of me knows they have to face justice.""", 58, 11)

    add_note("""Agent Moss asked if I'd consider joining the federal task force permanently.
    Better resources, bigger cases, more impact. But I'd have to leave the city. Leave the streets
    I know. I told her I'd think about it.""", 59, 14)

    add_note("""Dr. Reeves showed me the new neural interface design. Sleeker, more powerful,
    better integrated. It looks like science fiction. Then again, so do I. The future keeps
    arriving whether we're ready or not.""", 60, 16)

    add_note("""Sometimes I dream in pure data - streams of numbers, pattern recognition algorithms,
    probability matrices. I wake up exhausted, uncertain if I actually slept. The boundary between
    consciousness and computation thins every day.""", 61, 3)

    add_note("""Final case report submitted. 247 pages of evidence, testimony, analysis. Every
    detail documented. Future prosecutors will have everything they need. My job is done.
    But the questions remain.""", 62, 13)

    add_note("""Visited the ocean today. Just stood at the water's edge, listening to waves.
    My audio implants analyzed frequency, amplitude, pattern. But beneath the data, I felt
    something simpler - peace. Maybe I'm still human after all.""", 63, 17)

    add_note("""Chen Li sent photos of Sector 7's new cultivation tanks. Green and alive.
    Whatever happens with the trial, this facility will continue feeding people, providing
    fuel. The work goes on. Life persists.""", 65, 10)

    add_note("""Marcus Webb got three years probation, community service. Fair sentence for his
    cooperation. He sent an apology letter. I read it once, filed it away. Forgiveness isn't
    my department. Justice is.""", 66, 14)

    add_note("""The enhancements made me a better detective. But did they make me a better person?
    I enforce the law more effectively, but understanding it? Feeling its weight? That's harder
    when you process morality as algorithms.""", 67, 21)

    add_note("""Found an old photo - me before the surgery, before the implants. I look... softer.
    More uncertain. Weaker? Or more human? The person in that photo wouldn't have solved this case.
    But he might have been happier.""", 68, 19)

    add_note("""New case file landed on my desk. Corporate espionage at genetic research facility.
    Pattern recognition algorithms flagging similarities to the algae investigation. Here we go again.""", 70, 9)

    add_note("""Surgery tomorrow. Dr. Reeves promises I'll wake up improved - faster processing,
    clearer perception, better integration. But will I wake up as me? Or as something new wearing
    my memories?""", 71, 22)

    add_note("""Pre-surgery meditation. Trying to center myself, find the core of who I am beneath
    the chrome and circuitry. Identity isn't just memory. It's continuity of purpose. I am a
    detective. That hasn't changed. That won't change.""", 72, 6)

    add_note("""Last entry before surgery. To whoever reads this - whether it's a future version
    of me or someone investigating my case - remember: The enhancements are tools. The humanity
    is the choice. Stay human. Stay just. The rest is details.""", 72, 7)

    # Extra notes for temporal clustering and entity richness

    add_note("""Industrial District 9 pattern analysis: Seventeen abandoned facilities within half-mile
    radius of Verdant Solutions location. Criminal activity reports up 40% in past two years.
    Economic dead zones breed operational security.""", 11, 15)

    add_note("""Boreal Industries financial records show declining market share. Competitors like
    Helios Chemical taking business. Motivation to cut corners on security? Possible but unproven.""", 13, 17)

    add_note("""Riverside District demographics: Mixed income, high transience, minimal community
    cohesion. Perfect for maintaining a safe house. Neighbors don't know each other, don't report
    suspicious activity. Urban anonymity.""", 20, 21)

    add_note("""Green Horizon Coalition's board of directors: Mix of environmental scientists,
    activists, former politicians. Public funding from donations, grants. Private funding? That's
    where it gets murky. Shell companies, offshore accounts.""", 32, 18)

    add_note("""Atlas BioCorp's classified contracts: Defense Department, Department of Energy,
    three foreign governments. Deepwater Station is just one project. How many other facilities
    are developing weaponized biology? Terrifying thought.""", 33, 16)

    # Final notes for continuity

    add_note("""Post-surgery recovery log, Day 1: New interface coming online. Processing speed
    increased by 40%. Visual clarity perfect. But there's a gap - memories from the last week
    of the investigation feel distant, like watching someone else's life. Is this me?""", 75, 10)

    add_note("""Post-surgery Day 5: Dr. Reeves says adaptation is proceeding normally. But what's
    normal for someone who's 60% synthetic? The Tanaka case keeps running through my mind.
    New neural pathways processing it differently. Same facts, different interpretation?""", 78, 14)

    add_note("""Received commendation for closing the algae farm sabotage case. Department ceremony,
    official recognition. Chief shook my mechanical hand. I felt nothing. Not pride, not satisfaction.
    Just the awareness that this is my function. I'm very good at my function.""", 80, 16)

    add_note("""Agent Moss called again about the federal task force. This time I said yes.
    The city will always be here. The crimes won't stop. But maybe at the federal level, I can
    prevent catastrophes instead of just solving them. New chapter.""", 82, 11)

    add_note("""Final visit to Sector 7. Algae tanks at full production. Chen Li gave me a tour,
    showed me the new security measures. Everything learned from the attacks. "You saved this place,"
    she said. I corrected her: "I stopped the people who destroyed it." There's a difference.""", 85, 13)

    add_note("""Packing up my desk. Fifteen years in this precinct. Starting with the feds next month.
    Detective Rivera organizing a farewell party. I hate parties. But I'll go. For her. For the
    human connection. That's what makes this job matter.""", 87, 17)

    add_note("""Last night in my apartment. Boxes packed, lease terminated. New life, new city,
    new cases. The enhancements will come with me. The questions will too. Who am I? What am I?
    Does it matter as long as I do the right thing? Still searching for answers.""", 89, 20)

    # Additional scattered notes for richness (reaching 150 total)

    add_note("""Site inspection at Helios Chemical Distribution Center. Perimeter security excellent,
    camera coverage comprehensive. If TK-47 was stolen from here, it would have been documented.
    Their logs are clean. Lead is probably a dead end.""", 2, 13)

    add_note("""Running facial recognition on Industrial District 9 surveillance feeds. Multiple matches
    for Dr. Park entering the warehouse over past six months. She's been operating there regularly.
    This is definitely their base of operations.""", 11, 17)

    add_note("""Interview notes on Sector 7 night shift crew. Three workers mention seeing unusual vehicle
    in parking lot around midnight before the attack. Dark van, no plates visible. Forensics couldn't
    pull anything useful from security footage. Professional job.""", 2, 16)

    add_note("""The algae cultivation process is fascinating. Each farm grows specific strains optimized
    for different products. Sector 7's strains convert CO2 to biofuel with 40% efficiency. Revolutionary
    technology. Which makes the attacks even more senseless.""", 2, 19)

    add_note("""Marcus Webb's bank records show the $5,000 payment came from cryptocurrency wallet,
    untraceable. Whoever recruited him knew how to cover their tracks. Professional criminal
    organization or very tech-savvy activists?""", 6, 9)

    add_note("""Nova Cultivation Center damage assessment: 2.3 million in losses, three weeks of
    production down. Insurance covering most of it, but impact on supply chain significant.
    Pharmaceutical companies already complaining about delays.""", 9, 9)

    add_note("""Decryption progress on Park's encrypted files: Found detailed facility schematics,
    employee schedules, security protocols for six algae farms. They've been planning this for months,
    maybe years. Methodical, patient, strategic.""", 24, 17)

    add_note("""Interviewed former Green Horizon Coalition member. She left organization last year,
    claims they've become too radical. Mentioned Tanaka by name - said he's brilliant but fanatical.
    "He'll do anything to stop corporate biology," she said. Chilling.""", 33, 11)

    add_note("""Deepwater Station captain's log review: Station has been operational for two years,
    no incidents until now. Atlas keeping classified project very quiet. Military contract worth
    200 million. No wonder security is paranoid.""", 34, 16)

    add_note("""Post-arrest interview with Dr. Park: She's intelligent, articulate, completely unrepentant.
    "You'll understand when the oceans die," she said. "We tried to stop it legally. Nobody listened."
    Zealotry justified by crisis. Tale as old as time.""", 35, 9)

    add_note("""Federal prosecutor building case: Multiple charges including sabotage, conspiracy, theft
    of trade secrets, environmental terrorism. Tanaka and Park facing 20-40 years each. Their team
    members negotiating plea deals. Justice system in motion.""", 36, 14)

    add_note("""Chen Li mentioned something interesting: Sector 7 was working on a new strain that could
    clean up oceanic dead zones. Atlas kept it quiet, didn't want competitors knowing. If Tanaka knew
    about this, maybe his targets weren't random. Maybe he was eliminating corporate hope.""", 37, 11)

    add_note("""My neural implant saved detailed recordings of the Deepwater confrontation. Every word,
    every gesture, every biometric reading. Perfect evidence for trial. But also perfect proof that
    I'm not quite human anymore. Mixed feelings about that.""", 38, 19)

    add_note("""Detective Rivera shared case files on three similar attacks in Europe last year. Same MO,
    same messaging, never solved. Green Horizon Coalition active in those regions too. This is bigger
    than one city, bigger than one country. International movement.""", 39, 15)

    add_note("""Reading Atlas BioCorp's internal communications about the classified project. They knew
    the risks. They developed protocols. They got approval from oversight committees. Everything by
    the book. And yet, Tanaka might be right about the danger.""", 40, 18)

    add_note("""Thomas Kaine's interrogation finally broke him. He revealed three other moles in various
    facilities. FBI executing arrests simultaneously. Network is deeper than we thought. This will
    take months to fully unravel.""", 41, 16)

    add_note("""Forensic analysis of Chrysalis algae samples: The technology is legitimate, groundbreaking
    even. Could revolutionize environmental cleanup. If Tanaka and Park had pursued this legally,
    they'd be heroes. Instead they're criminals. The waste of it makes me angry.""", 42, 13)

    add_note("""Site visit to Meridian Farms with Dr. Kim. She's implementing new security measures
    based on lessons learned. Biometric access, redundant camera systems, AI anomaly detection.
    The attacks forced evolution. Silver lining, perhaps.""", 43, 16)

    add_note("""Agent Moss sent me preliminary psych evaluations of Tanaka and Park. Both show patterns
    of ideological fixation, moral certainty, ends-justify-means thinking. Classic profiles of
    people who become terrorists for causes they believe are righteous.""", 44, 14)

    add_note("""Found Verdant Solutions' original business plan in the abandoned warehouse. It started
    legitimate - ecological consulting, restoration projects. But funding dried up. Green Horizon
    Coalition stepped in with conditions. Money corrupts even good intentions.""", 45, 19)

    add_note("""My optical implant glitches are getting worse. Seeing phantom images, depth perception
    off by centimeters. Dr. Reeves says the stress of the case accelerated deterioration. The
    price of pushing enhanced systems beyond their limits. The price of being what I am.""", 46, 21)

    add_note("""Marcus Webb released on bail pending trial. Saw him at the courthouse. He wouldn't
    meet my eyes. Shame? Fear? Regret? My emotion-reading algorithms can't process ambiguous signals.
    Sometimes the enhanced senses make me miss the obvious.""", 48, 14)

    add_note("""Boreal Industries CEO reached out to thank me. Their reputation took a hit from the
    investigation even though they were cleared. Public relations matter more than truth in corporate
    world. Depressing realization.""", 49, 16)

    add_note("""Found Park's personal journal in evidence. She wrote about her childhood by the ocean,
    watching dolphins, dreaming of marine biology. Then she watched industrial runoff kill the bay.
    Idealism born from trauma. Understanding her doesn't excuse her, but it humanizes her.""", 50, 18)

    add_note("""Sector 7 full operations report: Production back to 100%, new contracts signed, expansion
    planned. Crisis averted, business continues. Life goes on. The machinery of civilization grinds
    forward, indifferent to individual dramas.""", 51, 12)

    add_note("""Agent Moss invited me to her federal task force orientation session. Room full of
    enhanced agents - cyborgs, augmented, genetically modified. I'm not alone. There are others
    like me, walking the line between human and machine, trying to do good.""", 53, 15)

    add_note("""Reviewed footage of Tanaka's arrest. In that moment when he realized it was over, I saw
    not anger but sadness. He believed he was saving the world. He sacrificed everything for that
    belief. He was wrong about the method but maybe not about the danger.""", 54, 19)

    add_note("""Dr. Volkov sent me a message: "Thank you for stopping them legally." He did it the right
    way - whistleblowing, testimony, public accountability. Slower, harder, but legitimate. The path
    Tanaka should have taken. Integrity matters.""", 55, 21)

    add_note("""The new neural interface will have better emotional regulation, Dr. Reeves says. But I
    told her to leave that module disabled. If I can't feel frustration, anger, sadness, what's the
    point of justice? The emotions are what make the work matter.""", 56, 23)

    add_note("""Federal trial date set: Six months from now. I'll testify, present evidence, face the
    defendants. The system works slowly but it works. Due process protects us all, even the guilty.
    That's worth defending.""", 58, 16)

    add_note("""Chen Li sent photos of new Sector 7 algae strains. Vibrant greens, blues, even some
    bioluminescent varieties. Life persisting, adapting, growing. Maybe there's hope for both
    technology and nature. Maybe we don't have to choose.""", 59, 19)

    add_note("""Packing my case files for the move. Every note, every photo, every piece of evidence
    tells a story. The algae farm case will stay with me. Not because of the arrest or the glory,
    but because of what it taught me about conviction, consequence, and cost.""", 63, 18)

    add_note("""Last briefing with Rivera. She's crying - not sad, but proud. "You're going to do
    great things," she says. I tell her I'm just going to do my job. But maybe that's enough.
    Maybe being good at your function is its own meaning.""", 64, 16)

    add_note("""Final systems check before surgery. Backing up neural interface data, exporting memory
    logs, preserving what I can. But some memories are stored in the connections themselves, in the
    way neurons wire together. Will I lose this case when they upgrade me? Will I lose myself?""", 72, 3)

    add_note("""Watching sunrise over the city one last time from my apartment. The enhanced vision
    shows me wavelengths humans can't perceive. But the beauty? That's in the organic brain, the
    human part. The part that still feels wonder. The part I need to keep.""", 89, 6)

    add_note("""Received anonymous package - a pressed flower and note: "Thank you for stopping us before
    we went too far - E.P." Dr. Park, from prison. Acknowledgment? Apology? Understanding? I don't
    know. But I'll keep the flower. Proof that even in darkness, people can find light.""", 83, 14)

    add_note("""Federal orientation complete. New badge, new credentials, new purpose. Agent Moss introduced
    me to the team. They welcomed me - cyborg, human, machine, whatever I am. Here, I'm just another
    detective trying to make the world a little safer. That's enough.""", 84, 10)

    add_note("""First federal case file arrived: Biotech espionage in Seattle. Familiar patterns,
    different players. The work continues. The questions remain. But now I have resources, support,
    a team. Maybe this is where I belong. Maybe this is who I'm meant to be.""", 86, 13)

    add_note("""Visited Deepwater Station one final time before transfer. The algae tanks bubble with
    engineered life. Dangerous? Maybe. Revolutionary? Definitely. Progress always carries risk. Our
    job is managing that risk, not stopping progress. Balance, not extremism.""", 88, 15)

    return notes


def get_demo_metadata() -> dict:
    """
    Get metadata about the demo scenario for display purposes.

    Returns:
        Dictionary with scenario information
    """
    return {
        "title": "The Cyborg Detective: Algae Farm Sabotage",
        "protagonist": "Anonymous Cyborg Detective",
        "setting": "Near-future city with advanced biotechnology and cybernetic enhancements",
        "timespan": "~90 days of investigation",
        "note_count": 150,
        "key_characters": [
            "Cyborg Detective (narrator)",
            "Dr. Kenji Tanaka (primary suspect, environmental activist)",
            "Dr. Eliza Park (Tanaka's partner, former researcher)",
            "Chen Li (Sector 7 site manager)",
            "Marcus Webb (security guard, accomplice)",
            "Detective Rivera (City Precinct 12)",
            "Agent Sarah Moss (Federal investigator)",
            "James Corrigan (Atlas BioCorp security chief)",
            "Dr. Mikhail Volkov (former Atlas researcher)",
            "Thomas Kaine (mole, environmental activist)",
            "Dr. Sarah Kim (Meridian Farms manager)",
            "Dr. Reeves (cyborg medical specialist)"
        ],
        "key_locations": [
            "Sector 7 Algae Farm",
            "Meridian Farms",
            "Nova Cultivation Center",
            "Deepwater Station (offshore platform)",
            "Industrial District 9",
            "Riverside District",
            "Verdant Solutions warehouse",
            "City Precinct 12",
            "Atlas BioCorp headquarters"
        ],
        "key_organizations": [
            "Atlas BioCorp (biotech corporation)",
            "Verdant Solutions (environmental front company)",
            "Green Horizon Coalition (environmental consortium)",
            "Helios Chemical (industrial supplier)",
            "Boreal Industries (chemical manufacturer)",
            "Federal Biotech Crimes Task Force"
        ],
        "themes": [
            "Cyborg identity and humanity",
            "Environmental activism vs corporate interests",
            "Ends justifying means",
            "Technological enhancement and its costs",
            "Justice vs vengeance",
            "Personal sacrifice for the greater good"
        ]
    }
