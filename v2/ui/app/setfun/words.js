// Everything Volt says about the settings: topic -> [id, text]. A line that has been recorded (audio/voice, script.json) is heard; one that has not is shown as text
// for as long as it would take to say it. Nothing has to change here when a recording arrives. Ids without "set_" are older recordings that fit here, too.
// Topics marked `silent` are only ever read: they belong to moments in which nothing can be heard.
export const WORDS = {
  // all sound
  'master.up': [['set_up_1', 'Oh. Louder.'], ['set_up_2', 'More of everything. ...More of me.'], ['set_up_3', 'A little louder. ...I noticed.'], ['hello_4'], ['key_any_1'], ['self_2']],
  'master.upbig': [['set_loud_1', 'Oh. Louder! ...That is loud.'], ['set_loud_2', 'Now the neighbours know me, too.'], ['set_loud_3', 'I can feel that in my bolts.'], ['hello_4'], ['fgt_hurt_2'], ['wins_2']],
  'master.max': [['set_max_1', 'That is all there is. ...I asked.'], ['set_max_2', 'What? ...I said: what?'], ['set_max_3', 'My paint is moving.'], ['fgt_hurt_1'], ['hello_1']],
  'master.down': [['set_down_1', 'Quieter. ...As you wish.'], ['set_down_2', 'Was it something I said?'], ['set_down_3', 'I was not shouting. ...I am built like this.'], ['menu_settings', 'Am I too loud? ...Better?'], ['pow_off_2'], ['sulk_1']],
  'master.low': [['set_low_1', 'I can do quiet. ...Listen.'], ['set_low_2', 'Come closer. ...Closer.'], ['night_2'], ['col_try4']],
  'master.zero': [['', 'Hello? ...Is this on?'], ['', 'I am speaking. ...You will have to trust me.'], ['', 'That was my best sentence. ...A pity.']],
  // music
  'music.up': [['set_mup_1', 'My knee likes this one.'], ['set_mup_2', 'Louder. ...My hips have a plan.'], ['dance_1', 'My teacher cried.'], ['key_any_2']],
  'music.max': [['set_mmax_2', 'I cannot stop. ...Do not help me.'], ['set_mmax_3', 'This is not dancing. ...This is maintenance.']],
  'music.down': [['set_mdown_1', 'Softer. ...A slow one, then.'], ['set_mdown_2', 'The band is offended. ...I can tell.'], ['set_mdown_3', 'I was only getting warm.'], ['dance_3']],
  'music.zero': [['dbrk_1', 'I was dancing.'], ['dbrk_3', '...You don\'t like music.'], ['set_mzero_1', 'Nobody saw the leg.']],
  // effects
  'effects.up': [['set_eup_2', 'That is good steel. ...Mine.'], ['set_eup_3', 'I sound expensive.']],
  'effects.max': [['set_emax_1', 'Dinner is ready.'], ['knuck_1', 'That sound was expensive.']],
  'effects.down': [['set_edown_1', 'Like a cat. ...A heavy cat.'], ['set_edown_3', 'Now I can sneak.']],
  'effects.zero': [['knock_1', 'Hello?'], ['set_ezero_2', 'Either I am broken, or I am velvet.']],
  // voice: he takes that one personally
  'voice.up': [['set_vup_1', 'More of my voice. ...You have taste.'], ['set_vup_2', 'Oh. Louder. ...You want the details.'], ['set_vup_3', 'Good. The back row missed a word.'], ['key_v_3'], ['self_2'], ['key_any_2'], ['key_v_4']],
  'voice.max': [['set_vmax_2', 'This is my outdoor voice.'], ['tri_2', 'Ha. ...Excuse me.'], ['wins_2'], ['fgt_won_2'], ['hello_4']],
  'voice.down': [['set_vdown_1', 'I see. ...I see.'], ['set_vdown_2', 'You want less of this? ...Of this?'], ['set_vdown_3', 'Fine. ...I will mumble beautifully.'], ['menu_settings', 'Am I too loud? ...Better?'], ['pow_off_2'], ['sulk_1'], ['wait_9']],
  'voice.low': [['set_vlow_1', 'Now I sound like a cupboard.'], ['col_try4', 'Softly.'], ['night_2'], ['sulk_3']],
  'voice.zero': [['', 'I have an excellent voice. ...Ask anybody.'], ['', 'I am taking this personally.'], ['', 'And that was the point of the story.']],
  // the knob is back where it was; to and fro; a slider moved while everything is muted
  same: [['set_same_1', 'Back where it was. ...A nice trip.'], ['key_same_2'], ['key_std_1'], ['key_same_1']],
  sea: [['menu_dither', 'I can only turn my head so often.'], ['set_sea_1', 'Stop. Please. ...I just had oil.']],
  deaf: [['', 'It moves. ...But I am on mute.'], ['', 'Mute first. ...Then we talk.'], ['', 'Lovely. ...I hear nothing.']],
  // mute. The question comes before he is muted: when somebody hesitates over the switch
  sure: [['set_sure_1', 'You are sure you want to do this?'], ['set_sure_2', 'Careful. ...That one is me.'], ['set_sure_3', 'We can talk about this. ...For now.'], ['pow_off_1'], ['wait_9'], ['pow_guard_2']],
  unmute: [['set_back_1', 'And that is why I am-- ...Oh.'], ['set_back_2', 'Hello! ...Hello.'], ['set_back_3', 'Where was I? ...Everywhere.'], ['hello_1', 'You can hear me? ...You missed a lot.'], ['hello_2', 'I have been handsome in silence.'], ['hello_4', 'Finally. Somebody with ears.'], ['pow_wake_9', 'I heard everything. What did you say?'], ['pow_off_2', 'I was not finished.']],
  // subtitles
  'subs.on': [['set_son_2', 'All of it in writing. ...I checked.']],
  'subs.off': [['set_soff_2', 'I was still reading that.'], ['found_2', 'I was reading.']],
  // what he remembers
  forget: [['set_new_1', 'Good day. I am Volt. ...And you are?'], ['set_new_2', 'Have we met? ...You would remember.'], ['pow_wake_2', 'Who am I? Ah. Yes. Magnificent.']],
  'forget.again': [['set_new_4', 'Good day. I am Volt. ...Why are you laughing?']],
  // the picture
  'quality.high': [['set_qhigh_1', 'Every scratch. ...Not every scratch.'], ['self_2', 'They are all my good side.'], ['col_4', '...It does suit me.']],
  'quality.medium': [['set_qmed_1', 'Medium. ...I am a large.']],
  'quality.low': [['col_try1', 'Worse.'], ['set_qlow_1', 'Where did everybody go?'], ['set_qlow_2', 'I look soft. ...Do not tell Ronin.'], ['wipe_1', 'That is where I keep the world.']],
  'quality.auto': [['set_qauto_1', 'You let the machine decide. ...I like that.']],
  'hints.on': [['set_hon_1', 'I will tell you what he is up to. ...He hates that.']],
  'hints.off': [['set_hoff_1', 'No hints. ...I know something.'], ['set_hoff_2', 'My lips are sealed. ...I have none.']],
  'calm.on': [['stat_1', 'I am furniture.'], ['set_con_1', 'Slowly. ...I have all day.']],
  'calm.off': [['set_coff_2', 'My foot was asleep. ...Both of them.']],
  'fps.on': [['set_fon_1', 'They are counting me.']],
  'fps.off': [['set_foff_1', 'Good. ...One does not count an artist.']],
  'strobe.full': [['set_lfull_1', 'One sunglass. ...I only need one.']],
  'strobe.soft': [['set_lsoft_1', 'Soft light. ...It is kind to all of us.'], ['set_lsoft_2', 'There you are.']],
  'full.on': [['dodge_1', 'I am this big. ...How?']],
  'full.off': [['set_small_1', 'Did the room shrink? ...Or did I grow?']],
  // the three pages
  'tab.sound': [['set_tabs_1', 'Sound. ...My favourite part of me.']],
  'tab.picture': [['set_tabp_1', 'Pictures of me, I hope.']],
  'tab.controls': [['set_tabc_2', 'So this is where the fingers live.']],
  // his own pranks
  push: [['col_1', '...You clicked something.'], ['set_push_1', 'It moved by itself. ...They do that.'], ['thr_5', 'Nobody saw that.']],
  paper: [['hide_2', 'There is nobody in here.']],
  letter: [['same_shoulder', 'It\'s not loose. ...It\'s loose.'], ['thr_15', 'Everything here is original.']],
  core: [['pow_guard_1', 'That one is private.'], ['pow_guard_2', 'We have talked about this.']],
}
// what stands on the sign that he holds up while nobody can hear him
export const SIGNS = [['YOU ARE', 'SURE?'], ['HELLO?'], ['I WAS', 'TALKING'], ['THAT WAS', 'A GOOD ONE'], ['PRESS M.', 'PLEASE.'], ['VOLT,', 'SILENT FILM']]
export const BOARDS = [{ kind: 'spell', bad: 'VOTL', good: 'VOLT', sub: 'speaking' }, { kind: 'flip', good: 'HELLO.', sub: 'I am Volt.' }, { kind: 'point', good: 'BLAH.', sub: 'beautifully said' }]
