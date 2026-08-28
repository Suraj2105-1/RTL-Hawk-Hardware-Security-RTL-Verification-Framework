// ==============================================================================
// Testbench: fault_tb
// Description: Fully parameterized hardware fault injection testbench.
// Supports runtime command-line arguments via $value$plusargs for automated
// batch fault campaigns (e.g. +FAULT_ENABLE=1 +FAULT_TYPE=1 +FAULT_BIT=3).
// ==============================================================================

`timescale 1ns/1ps

module fault_tb;

logic clk;
logic rst;
logic start;

logic [7:0] plaintext;
logic [7:0] key;

logic       fault_enable;
logic [1:0] fault_type;
logic [2:0] fault_bit;

logic [7:0] state_reg_out;
logic [7:0] substituted_out;
logic [7:0] ciphertext;
logic       valid;

// Instantiate Device Under Test (DUT)
crypto_core dut (
    .clk(clk),
    .rst(rst),
    .start(start),
    .plaintext(plaintext),
    .key(key),
    .fault_enable(fault_enable),
    .fault_type(fault_type),
    .fault_bit(fault_bit),
    .state_reg_out(state_reg_out),
    .substituted_out(substituted_out),
    .ciphertext(ciphertext),
    .valid(valid)
);

// 100 MHz clock generation
always #5 clk = ~clk;

// Plusargs variables
integer p_in, k_in, fe_in, ft_in, fb_in;

initial begin
    $dumpfile("simulation/fault.vcd");
    $dumpvars(0, fault_tb);

    // Default configuration
    plaintext    = 8'h3A;
    key          = 8'h5C;
    fault_enable = 1'b0;
    fault_type   = 2'b00;
    fault_bit    = 3'b000;

    // Parse runtime command-line plusargs if provided
    if ($value$plusargs("PLAINTEXT=%h", p_in))   plaintext    = p_in[7:0];
    if ($value$plusargs("KEY=%h", k_in))         key          = k_in[7:0];
    if ($value$plusargs("FAULT_ENABLE=%d", fe_in)) fault_enable = fe_in[0];
    if ($value$plusargs("FAULT_TYPE=%d", ft_in))   fault_type   = ft_in[1:0];
    if ($value$plusargs("FAULT_BIT=%d", fb_in))    fault_bit    = fb_in[2:0];

    clk = 0;
    rst = 1;
    start = 0;

    #20;
    rst = 0;

    // Cycle 1: Start encryption (Key Mixing -> State Register)
    start = 1;
    #10;
    start = 0;

    // Cycle 2: Intermediate state evaluation & Fault Injection Window
    #10;

    // Cycle 3: Substitution & Output Mixing
    #10;

    $display("[RTL_SIM_OUTPUT] P=%h K=%h FE=%b FT=%b FB=%d -> Ciphertext=%h Valid=%b",
             plaintext, key, fault_enable, fault_type, fault_bit, ciphertext, valid);

    #20;
    $finish;
end

endmodule
