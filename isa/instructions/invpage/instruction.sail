val INVPAGE : operand(64) -> unit
function INVPAGE(address) = {
  invalidate_page(linear_address(address))
}
