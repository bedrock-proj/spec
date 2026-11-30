val CLRLINK : unit -> unit
function CLRLINK() = {
  LPC = zeros();
  LPA[A] = 0b0;
  LPA[PA] = zeros()
}
