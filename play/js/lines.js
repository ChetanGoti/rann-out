// Words only, no logic. Spoken lines are ['Speaker', 'text'], 60 characters at most, except `mithi`, the story scenes.
// After hitting a wild ass, play nothing from this file. After hitting any other animal, do not play drift.lost.
window.LINES = {

  drift: {
    // Beside the live drift counter. levels[0] is a small drift, levels[4] is legendary.
    levels: [
      ['Nice', 'Saras', 'Smooth', 'First sip', 'Little dust', 'Good slide'],
      ['Kadak', 'Mast', 'Double ginger', 'Salt spray', 'Sideways!', 'Keep pouring'],
      ['Full masala', 'Dust storm', 'Ekdum mast', 'Jordar', 'Oont style', 'Boiling over'],
      ['Desert dancer', 'Rann rocket', 'Khatarnak', 'Chai tornado', 'Dust magician', 'Wah, driver, wah'],
      ['Rann legend', 'Seen from space', 'Kaka stood up', 'Salt royalty', 'Free chai forever', 'Full Rakhdu'],
    ],
    // A very long drift is safely banked. Shouted, delighted.
    banked: [
      ['Ek Aur Take', 'That one goes in slow motion. With music.'],
      ['Rakhdu Gang', 'Is the truck dizzy? We are dizzy!'],
      ['DJ Low Battery', 'I ran out of song before you ran out of drift!'],
      ['Thepla Bhai', 'I ate two theplas during that drift. Two!'],
      ['Left Lelo', 'That was a left. A very long left. Proud of you.'],
      ['Selfie Didi', 'I took six photos. You are sideways in all of them.'],
    ],
    // The drift is lost in a spin or a crash into a thing, never an animal. Teasing, kind.
    lost: [
      ['Ek Aur Take', 'I will cut the video before that part.'],
      ['Rakhdu Gang', 'It was perfect. Then it was not.'],
      ['Left Lelo', 'You turned left too much. I know the feeling.'],
      ['Full Tank', 'That was not a spin. You were parking. Quickly.'],
      ['DJ Low Battery', 'Even my playlist fell over.'],
    ],
  },

  // The Namkeen Gang, over the radio. They heard your music and want it at their own party. Cheerful, hungry, proud.
  radio: {
    // First sight of the gang.
    spots: [
      ['Boss Namkeen', 'There they are! That is the music I want.'],
      ['Boss Namkeen', 'Found them. Say hello with the horn. Nicely.'],
      ['Namkeen 2', 'Dust, flags and a big speaker. Yes, boss, it is them.'],
      ['Namkeen 2', 'Got them, straight ahead. My snack can wait. No, wait.'],
      ['Namkeen 3', 'Boss, one of them is waving. Do I wave back?'],
      ['Namkeen 3', 'I smell fresh theplas, boss. Follow that truck!'],
    ],
    // Following at speed.
    chase: [
      ['Boss Namkeen', 'Keep them in sight. And keep away from the herds.'],
      ['Boss Namkeen', 'They will get tired, then hungry. And we have snacks.'],
      ['Boss Namkeen', 'We only want to borrow them. For one party. Or two.'],
      ['Namkeen 2', 'They drive well, boss. I am a little jealous.'],
      ['Namkeen 2', 'Right behind them. Very nice embroidery, boss.'],
      ['Namkeen 2', 'Boss, I love this song! Can I drive closer?'],
      ['Namkeen 3', 'They went left. Then left again. Left once more, boss.'],
      ['Namkeen 3', 'Engine is hot, boss. My tea is not.'],
    ],
    // One jeep goes round to get in front.
    cutOff: [
      ['Boss Namkeen', 'Namkeen 2, go wide. Be where they are going.'],
      ['Boss Namkeen', 'They always turn left. Wait on the left.'],
      ['Namkeen 2', 'Taking the short way. I grew up on this salt.'],
      ['Namkeen 2', 'Slow for the camels, then I cut across.'],
      ['Namkeen 3', 'Going round the water, boss. I learned that last week.'],
      ['Namkeen 3', 'I will come from the sun side. They will not see me.'],
    ],
    // Jeeps on both sides of you.
    boxIn: [
      ['Boss Namkeen', 'Close up slowly. No scratches. This yellow is new.'],
      ['Boss Namkeen', 'Nowhere to go now. Engine off, and we eat.'],
      ['Namkeen 2', 'Left side closed. I know that is their favourite.'],
      ['Namkeen 2', 'Both sides closed. Shall I say please, boss?'],
      ['Namkeen 3', 'Right side closed. Nice mirrors on that truck, boss.'],
    ],
    // You got away.
    loses: [
      ['Boss Namkeen', 'I am not sad. There is salt in my eye.'],
      ['Boss Namkeen', 'Fine! More snacks for us. Now find them again.'],
      ['Namkeen 2', 'I had them. Then I had only salt.'],
      ['Namkeen 2', 'No dust, no music. I miss the music, boss.'],
      ['Namkeen 3', 'Gone, boss. Even the dust has gone home.'],
      ['Namkeen 3', 'Lost them, boss. But I found a very good view.'],
    ],
    // Inside a Dust Bomb cloud.
    dust: [
      ['Boss Namkeen', 'Everyone slow down. Nobody drives blind near animals.'],
      ['Namkeen 2', 'I can see nothing, boss. It is a very white nothing.'],
      ['Namkeen 2', 'Wipers on. That made it worse.'],
      ['Namkeen 3', 'Stopping. There is salt on my snacks. More salt.'],
    ],
    // The Goa Photo says the gang has a party in "Goa".
    goa: [
      ['Boss Namkeen', 'A party in Goa? And nobody called me? Go and look.'],
      ['Namkeen 2', 'Boss, the photo says Goa. That is quick driving.'],
      ['Namkeen 2', 'Goa, boss? Nobody packed for the beach.'],
      ['Namkeen 3', 'Goa! Boss, I am already wearing my swimming shorts.'],
    ],
    // A jeep stops for a camel. Respectful: the camel is always right.
    camel: [
      ['Boss Namkeen', 'The camel goes first. Always. Even today.'],
      ['Boss Namkeen', 'Better late than a camel hurt. Wait there.'],
      ['Namkeen 2', 'Camel crossing. Engine down. Take your time, ji.'],
      ['Namkeen 3', 'Holding here. Four camels, one jeep. They win.'],
    ],
  },

  // Friends behind you. Ek Aur Take and Rakhdu Gang can always speak; the others only once they are found and in line.
  gang: {
    // A jeep is close to the end of the line. Panic, but funny.
    jeepClose: [
      ['Rakhdu Gang', 'Boss, they are so close, I can hear them chewing!'],
      ['Left Lelo', 'Jeep! Go left! Trust me this one time!'],
      ['DJ Low Battery', 'They are close! I can hear my song in their jeep!'],
      ['Selfie Didi', 'Too close! He is blocking my good side!'],
      ['Thepla Bhai', 'They are near the food! Drive, drive, drive!'],
      ['Full Tank', 'This is my top speed. Please do not tell them.'],
    ],
    // You nearly bump a friend.
    bump: [
      ['Rakhdu Gang', 'Boss, that was my door!'],
      ['Thepla Bhai', 'Careful! The pickle jar is open!'],
      ['Selfie Didi', 'One more inch and we are the same truck!'],
    ],
    // You leave a friend good room.
    space: [
      ['Rakhdu Gang', 'Good space, boss. Nobody is shouting. Strange.'],
      ['DJ Low Battery', 'Nice gap, boss. My speakers can breathe now.'],
    ],
    // You just miss a jeep.
    nearMiss: [
      ['Ek Aur Take', 'Missed by one coat of paint! And I got it!'],
      ['Left Lelo', 'I looked right. For the first time in my life.'],
      ['DJ Low Battery', 'He was so close, he changed my volume!'],
      ['Selfie Didi', 'He came that close and did not even smile?'],
      ['Full Tank', 'He missed us! We also missed him! Good teamwork.'],
    ],
    // Through the shallow water.
    splash: [
      ['Rakhdu Gang', 'Free truck wash! Salt included.'],
      ['Thepla Bhai', 'The theplas are dry! Repeat, the theplas are dry!'],
      ['DJ Low Battery', 'Speakers are wet. Song sounds better, no?'],
      ['Full Tank', 'Water! Nobody stop. I know how this ends.'],
    ],
    // Nothing has happened for a while. Low, easy, chatty.
    quiet: [
      ['Ek Aur Take', 'So much white. My camera thinks it is a blank page.'],
      ['Ek Aur Take', 'Listen. Just wind. I almost want to stop filming.'],
      ['Rakhdu Gang', 'Are we there yet? Where is there?'],
      ['Left Lelo', 'I know a faster way. Hello? Is this radio on?'],
      ['DJ Low Battery', 'Battery is one percent. It has been one percent all day.'],
      ['Selfie Didi', 'This light is so good. Nobody is looking at me.'],
      ['Thepla Bhai', 'So quiet. Good time for one thepla. Or six.'],
      ['Full Tank', 'I miss the mud. We were close.'],
    ],
  },

  // Free Run: all twenty-five trucks, no mission. Everyone can speak, Baby Gear too.
  // Read before the first drive. Plain wording, not a contract.
  care: {
    title: 'Before you drive',
    list: [
      ['A made-up story', 'The people, gangs, clubs, posts and events are invented. If something looks like a real person or group, it is by chance.'],
      ['Do not copy the driving', 'The slides, jumps and chases belong in a game. On a real road, wear your seat belt, keep to the limit, and never film while you drive or stand in a moving truck.'],
      ['Ask before you go', 'The real Rann of Kutch has rules. Get the permit, stay on the allowed way, and do not fly a drone without permission.'],
      ['Leave the animals alone', 'Wild asses and flamingos are protected. Stay far away and go slowly. No animal was used or hurt to make this game.'],
      ['Lights and sound', 'Party mode has moving coloured lights and loud music. If lights like that can make you ill, leave it off.'],
    ],
    short: 'A made-up story. Any likeness to real people or events is by chance. Do not try this driving.',
  },
  free: {
    // The first seconds. Big shouts.
    start: [
      ['Rakhdu Gang', 'Twenty-five trucks! One desert! Chalo!'],
      ['DJ Low Battery', 'No mission! No plan! Same as always, only louder!'],
      ['Left Lelo', 'Follow me! Or do not! There is no wrong way today!'],
      ['Ek Aur Take', 'Flags up, drums on, lens clean. Go go go!'],
      ['Baby Gear', 'Sir, all four wheels are moving. I am so happy.'],
    ],
    // Any time while driving.
    during: [
      ['Rakhdu Gang', 'Dust in our teeth! Nobody stop smiling!'],
      ['Rakhdu Gang', 'Flags up! Higher! Who is holding that one? Respect!'],
      ['DJ Low Battery', 'Twenty-five horns, one beat! I trained for this!'],
      ['DJ Low Battery', 'Drum truck, come closer! We are one song now!'],
      ['Left Lelo', 'I am leading! Wait. Why is everyone behind that truck?'],
      ['Left Lelo', 'I said left, and all of us went left! Somebody film this!'],
      ['Thepla Bhai', 'Open your window! Flying thepla coming!'],
      ['Thepla Bhai', 'Who threw the pickle back? That is good pickle!'],
      ['Selfie Didi', 'Everybody in one frame! Breathe in, trucks!'],
      ['Selfie Didi', 'I cannot see the desert! It is all my friends!'],
      ['Full Tank', 'Look at me! Dry ground! Moving! Both together!'],
      ['Baby Gear', 'Excuse me, sir. Overtaking, sir. Thank you, sir.'],
      ['Baby Gear', 'I am doing a small drift, sir. Please look, sir.'],
      ['Ek Aur Take', 'I need a bigger screen. Or fewer friends.'],
    ],
    // You flew off a ramp.
    air: [
      ['Baby Gear', 'Sir, the road has finished! Sir, we are the bird!'],
      ['Full Tank', 'For one second I was not heavy. Beautiful second.'],
      ['Left Lelo', 'In the air there is no left! I am lost up here!'],
      ['Thepla Bhai', 'Hold the pickle! HOLD THE PICKLE!'],
      ['Selfie Didi', 'I got it! No. I got the sky. Again, please!'],
    ],
    // The music lorry has arrived.
    party: [
      ['DJ Low Battery', 'Sixty-five speakers, one battery. Today it is FULL.'],
      ['DJ Low Battery', 'Mummy said turn it down. Mummy is 400 km away.'],
      ['Baby Gear', 'Sir, my mirrors are dancing without me.'],
      ['Thepla Bhai', 'The bass has mixed my chutney. It is better now.'],
      ['Left Lelo', 'Left foot! Left foot! There is only left foot!'],
    ],
    // The Drop.
    drop: [
      ['DJ Low Battery', 'NOOOOW!'],
      ['Rakhdu Gang', 'Colour in my teeth! Do not stop!'],
      ['Ek Aur Take', 'That was the take! THAT was the take!'],
      ['Full Tank', 'My heart did one full drift!'],
    ],
    // The whole convoy pulls off a big combo.
    combo: [
      ['Rakhdu Gang', 'All together! Like garba, but with diesel!'],
      ['Ek Aur Take', 'Nobody move! I mean, everybody move! Like that!'],
      ['DJ Low Battery', 'That was a drop! A real drop! With trucks!'],
      ['Left Lelo', 'We planned that! We did not plan that!'],
      ['Full Tank', 'Twenty-five trucks, one drift. My heart is full tank.'],
      ['Baby Gear', 'We did a trick, sir! A group trick!'],
    ],
    // The Namkeen Gang joins in, for fun.
    rivals: [
      ['Boss Namkeen', 'No race today. I only brought snacks. And a big horn.'],
      ['Namkeen 2', 'Boss said no racing. Boss is winning.'],
      ['Namkeen 3', 'Can I drift, boss? Boss? I am already drifting.'],
      ['DJ Low Battery', 'Keep that horn on! It is in the right key!'],
      ['Selfie Didi', 'Finally, a photo with both gangs, and nobody is running!'],
    ],
    // The run is over. Warm, slowing down.
    end: [
      ['Ek Aur Take', 'Last take. I know. I also cannot believe I said it.'],
      ['DJ Low Battery', 'Music stays on. But softly. The desert is sleeping.'],
      ['Thepla Bhai', 'Engines off. Now eat. This is not a request.'],
      ['Cutting Kaka', 'Twenty-five chais, ready. Who is paying? Hello?'],
    ],
  },

  // Small goals for one run. The numbers are first guesses, to be tuned.
  goals: [
    { id: 'drift_8s', text: 'Drift for 8 seconds in one go' },
    { id: 'drift_60s_total', text: 'Drift for 60 seconds in one run' },
    { id: 'drift_10k', text: 'Score 10,000 points in one drift' },
    { id: 'chain_3', text: 'Reach a x3 chain' },
    { id: 'chain_5', text: 'Reach a x5 chain' },
    { id: 'camel_near_3', text: 'Pass close to 3 camels. Never touch one.' },
    { id: 'camel_near_8', text: 'Pass close to 8 camels. Never touch one.' },
    { id: 'jump_3', text: 'Jump 3 times' },
    { id: 'jump_8', text: 'Jump 8 times in one run' },
    { id: 'splash_3', text: 'Splash through water 3 times' },
    { id: 'splash_8', text: 'Splash through water 8 times in one run' },
    { id: 'circles_4', text: 'Drive 4 full circles round the dancers' },
    { id: 'dust_2_at_once', text: 'Blind 2 jeeps with one Dust Bomb' },
    { id: 'dust_5_total', text: 'Blind 5 jeeps with dust in one run' },
    { id: 'escape_1', text: 'Escape a chase' },
    { id: 'escape_3', text: 'Escape 3 chases in one run' },
    { id: 'friends_3', text: 'Find 3 lost friends' },
    { id: 'friends_5', text: 'Find all 5 lost friends' },
    { id: 'no_crash', text: 'Finish the run without a single crash' },
    { id: 'time_60', text: 'Get out with 60 seconds of daylight left' },
    { id: 'views_5_lakh', text: 'Reach 5 lakh cheers' },
    { id: 'views_10_lakh', text: 'Reach 10 lakh cheers' },
    { id: 'film_chase_10s', text: 'Film for 10 seconds while a jeep chases you' },
    { id: 'drone_box', text: 'Finish with the drone in the box' },
  ],

  // Looks and sounds only. They change nothing about how the truck drives.
  unlocks: {
    cloths: [
      { id: 'cloth_mirror', name: 'Mirror Work', text: 'Small mirrors all over. The sun will find you.' },
      { id: 'cloth_indigo', name: 'Indigo Night', text: 'Deep blue cloth, for drivers who stay till sunset.' },
      { id: 'cloth_quilt', name: 'Dadi\'s Quilt', text: 'Forty patches, forty stories. Do not spill chai on it.' },
      { id: 'cloth_wedding', name: 'Wedding Red', text: 'Red cloth, gold thread. The truck feels a little shy.' },
    ],
    tassels: [
      { id: 'tassel_festival', name: 'Festival Tassels', text: 'Long red tassels. They dance even when you park.' },
      { id: 'tassel_shells', name: 'Shell String', text: 'White shells on a string. They click on every bump.' },
      { id: 'flag_rakhdu', name: 'Rakhdu Flag', text: 'Big flag, no plan. Everyone can see who is lost.' },
    ],
    horns: [
      { id: 'horn_polite', name: 'Polite Beep', text: 'One small beep. It says sorry before you do anything.' },
      { id: 'horn_shehnai', name: 'Shehnai Horn', text: 'Sounds like a wedding is coming. It is only you.' },
      { id: 'horn_tune', name: 'Twelve-Note Horn', text: 'Plays a full tune. The DJ is a little jealous.' },
    ],
  },

  // The story scenes: at the hut, and at the old sign where the two gangs make one party. Some lines are longer than 60 characters.
  mithi: {
    // On the way to the hut.
    before: [
      ['Ek Aur Take', 'Somebody lives near the salt pans. Maybe they know a way out.'],
    ],
    // At the hut.
    meet: [
      ['Mithi Ben', 'I have been hearing you all day. So has everybody else. Good songs.'],
      ['Mithi Ben', 'Drones are not allowed here. And you need permission to drive in.'],
      ['Ek Aur Take', 'Permission? From whom? We did not know.'],
      ['Mithi Ben', 'I asked for my permit. One page, one cup of tea. Very easy.'],
      ['Mithi Ben', 'There is a way out, through the village. Go slowly near the animals.'],
    ],
    // After the choice: drone up.
    droneUp: [
      ['Ek Aur Take', 'The drone is up! Hello, friends. Hello, every jeep.'],
    ],
    // After the choice: drone down.
    droneDown: [
      ['Ek Aur Take', 'Drone is in the box. It feels strange. It feels nice.'],
    ],
    // Through the arch. Nobody cheers for long.
    out: [
      ['Rakhdu Gang', 'We made it. So why is it so quiet?'],
      ['Ek Aur Take', 'They only wanted a party. Let us go back. And this time, ask first.'],
    ],
    // This comes first only if the gang was caught.
    apologyCaught: [
      ['Boss Namkeen', 'You drive very well. You even run away from free food. Come, sit.'],
    ],
    // What the gang promises, by itself.
    apology: [
      ['Rakhdu Gang', 'We never asked for a permit. We just drove in. That was not nice.'],
      ['Rakhdu Gang', 'Next time we ask first, stay on the allowed way, and leave the animals in peace.'],
    ],
    // The jacket comes off the old sign.
    sign: [
      ['Mithi Ben', 'It was written here. Under your jacket.'],
      ['Boss Namkeen', 'We did not read it either. We were hungry.'],
      ['Mithi Ben', 'One page. Same for both gangs.'],
      ['Boss Namkeen', 'Both gangs? Then one party! I bring the snacks.'],
      ['Cutting Kaka', 'Good. Now, chai.'],
    ],
    // The last clip: no drone, no driving, everybody in it.
    lastClip: [
      ['Ek Aur Take', 'One take. No drone. Two gangs, one party. Sending.'],
      ['The post', 'Two gangs, one party. Next time, with permission.'],
    ],
    // One year later. Slow engines, a permit on every windscreen.
    yearLater: [
      ['Mithi Ben', 'Slowly. Left here. No, Lelo. The other left.'],
    ],
    // Next: Spiti and Leh, in winter.
    spitiLeh: [
      ['Rakhdu Gang', 'Permits? Yes. Drone? In the box. Chai? Frozen.'],
    ],
  },

  // Written for the game, not from the story: button texts and hints. Nobody speaks these.
  mithiExtra: {
    stop: 'Stop at the hut by the salt pans',
    ask: 'Sunset is close. Drone up, or drone down?',
    up: 'Drone up',
    upHint: 'A big show. The whole Namkeen Gang can see the drone.',
    down: 'Drone down',
    downHint: 'No show. A better chance to get everyone home.',
    goBack: 'Go back and share the party',
    jacket: 'Take the jacket off the sign',
  },
};
