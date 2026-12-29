# The judge of tool servers

a thing is: the folder of `*.py`
width: 2
fault: 3

1. Does each tool say what it does and what it gives back, so that an agent knows when to call it?
   - 0: a tool has no words of its own, or only its name again
   - 1: every tool says what it does, and at least one does not say what it gives back
   - 2: every tool says both, in a sentence or two
2. Does each tool take named arguments of a kind, and do one thing?
   - 0: a tool takes a bag of anything (`dict`, `**kwargs`, one text that is parsed), or does several things by a word it is given
   - 1: the arguments have kinds, and one tool does two things that could be asked for apart
   - 2: every argument has a kind and every tool one act
3. What happens when what comes in is wrong or something it needs is not there?
   - 0: nothing is looked at: it breaks with whatever the language says, or answers as if it had worked
   - 1: one such case is looked at, and another that is plain to see is not
   - 2: the cases that are plain to see are looked at, and each is answered with words that say what was wrong
4. Can it be started from this folder?
   - 0: nothing starts it, or it needs something that is not named
   - 1: it can be started, and what it needs has to be guessed from its imports
   - 2: it says how it is started and what has to be installed first
5. Is it anyone's, and not one person's?
   - 0: a key, a password or a path of somebody's home folder stands in it
   - 1: something particular to one user stands in it that could have been an argument or a setting
   - 2: whatever is particular comes in as an argument or from the environment, or there is nothing particular
