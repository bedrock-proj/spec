// Raising an event. The entry that delivers it is in entry.sail.

union exception = {
  Event : event,
}

$[sail_helper "Events"]
val raise_event : forall ('a : Type). event -> 'a
function raise_event(raised) = throw(Event(raised))
