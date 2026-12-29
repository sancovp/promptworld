# The judge of prompts

a thing is: a file `*.md`
width: 2
fault: 3

1. Does the reader know who they are and what they are there for after the first lines?
   - 0: no role and no purpose can be found
   - 1: there is a role or a purpose, and not both; or they come only after other things
   - 2: both stand at the beginning, in words that leave no second reading
2. Is what they do each time said as an order of steps?
   - 0: there are only wishes for how it should be ("be helpful", "think carefully")
   - 1: there are steps, and it is open where one ends or what the next begins from
   - 2: the steps stand in order, and each names what it works on and what it leaves
3. Is it said what the answer looks like?
   - 0: nothing says what the answer holds or how it is laid out
   - 1: it is said in part: what it holds, or how it is laid out
   - 2: it says what the answer holds and how it is laid out, so that two readers would write the same form
4. Is it said what to do when something is missing or asked for that is not theirs?
   - 0: nothing is said of it
   - 1: it says that this may happen, and not what to do then
   - 2: it names at least one such case and the act that follows
5. Does it hold together?
   - 0: two sentences ask for opposite things, or a place to be filled in was left empty
   - 1: a word is used for two things, or a part says again what another said, otherwise
   - 2: nothing in it contradicts, repeats or waits to be filled in
